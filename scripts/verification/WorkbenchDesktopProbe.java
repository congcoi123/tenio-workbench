/*
The MIT License

Copyright (c) 2016-2027 kong <congcoi123@gmail.com>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
*/

import com.tenio.client.ClientEvent;
import com.tenio.client.ClientOptions;
import com.tenio.client.TenioClient;
import com.tenio.client.data.DataMap;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.BooleanSupplier;

/** Headless official SDK peer for a generated Workbench starter. */
public final class WorkbenchDesktopProbe {

    /** Maximum time for each confirmed network step, in seconds. */
    private static final int TIMEOUT_SECONDS = 20;
    /** Maximum SDK events drained per poll. */
    private static final int EVENT_BUDGET = 64;
    /** Pause between bounded event polls, in milliseconds. */
    private static final int POLL_PAUSE_MILLISECONDS = 10;
    /** Grid Studio board size in cells. */
    private static final int CELL_COUNT = 48;

    private WorkbenchDesktopProbe() {
    }
    private static void waitFor(TenioClient client, BooleanSupplier condition,
            AtomicReference<String> failure, String step) throws Exception {
        long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(TIMEOUT_SECONDS);
        while (!condition.getAsBoolean()) {
            client.pollEvents(EVENT_BUDGET);
            if (failure.get() != null) { throw new IllegalStateException(failure.get()); }
            if (System.nanoTime() >= deadline) { throw new IllegalStateException("Timed out " + step); }
            Thread.sleep(POLL_PAUSE_MILLISECONDS);
        }
    }
    private static void require(boolean valid, String text) {
        if (!valid) { throw new IllegalStateException(text); }
    }
    /**
     * Connects to the generated server and verifies two committed edits shared with the web peer.
     * @param args named Stream port and readiness file
     * @throws Exception if a connection, message or state verification fails
     */
    public static void main(String[] args) throws Exception {
        var connected = new AtomicBoolean();
        var failure = new AtomicReference<String>();
        var snapshot = new AtomicReference<DataMap>();
        try (var client = new TenioClient()) {
            client.addEventListener(ClientEvent.Type.CONNECTED, e -> connected.set(true));
            client.addEventListener(ClientEvent.Type.ERROR, e -> failure.set(e.toString()));
            client.addEventListener(ClientEvent.Type.CONNECT_FAILED, e -> failure.set(e.toString()));
            client.addEventListener(ClientEvent.Type.DISCONNECTED, e -> failure.set(e.toString()));
            client.addEventListener(ClientEvent.Type.MESSAGE, e -> {
                if (e.getMessage().getData() instanceof DataMap map) { snapshot.set(map); }
            });
            client.connect(ClientOptions.Builder.newInstance("tcp://127.0.0.1:" + args[0]).build());
            waitFor(client, connected::get, failure, "Stream connection");
            require(client.send(new DataMap().putString("action", "login")), "login admission");
            waitFor(client, () -> snapshot.get() != null, failure, "welcome");
            require(snapshot.get().getLong("revision") == 0, "initial revision");
            Files.writeString(Path.of(args[1]), "ready");
            waitFor(client, () -> snapshot.get().getLong("revision") >= 1, failure, "browser mutation");
            require(snapshot.get().getByteArray("cells")[0] == 1, "browser mutation missing");
            require(client.send(new DataMap().putShort("op", (short) 1).putInteger("cell", 1)), "update admission");
            waitFor(client, () -> snapshot.get().getLong("revision") >= 2, failure, "desktop mutation");
            byte[] cells = snapshot.get().getByteArray("cells");
            require(cells[0] == 1 && cells[1] == 1 && cells.length == CELL_COUNT, "desktop final state");
            System.out.println("DESKTOP_ZERO_PASS revision=" + snapshot.get().getLong("revision"));
        }
    }
}
