package @PACKAGE@.server;

import @PACKAGE@.shared.Protocol;
import com.tenio.common.data.DataCollection;
import com.tenio.common.data.msgpack.element.MsgPackMap;
import com.tenio.common.data.zero.ZeroMap;
import com.tenio.core.bootstrap.annotation.Autowired;
import @TENIO_ANNOTATION_PACKAGE@.EventHandler;
import com.tenio.core.entity.define.result.ConnectionAdmission;
import com.tenio.core.handler.AbstractHandler;
import com.tenio.core.handler.event.EventConnectionEstablishedResult;
@HOST_IMPORT@
/**
 * Creates one demo identity per local connection and initializes its workspace.
 */
@HOST_ANNOTATION@@EventHandler
public final class ConnectionHandler extends AbstractHandler
        implements EventConnectionEstablishedResult<DataCollection> {
    @Autowired
    private BoardService board;

    @Override
    public void onConnectionEstablishedResult(ConnectionAdmission<DataCollection> admission) {
        if (admission.isRefused() || admission.connection().isEmpty() || admission.message().isEmpty()) {
            return;
        }
        var connection = admission.connection().orElseThrow();
        var message = admission.message().orElseThrow();
        Object action;
        if (message instanceof ZeroMap zero && zero.containsKey(Protocol.ACTION)) {
            action = zero.getZeroElement(Protocol.ACTION).getData();
        } else if (message instanceof MsgPackMap messagePack) {
            action = messagePack.get(Protocol.ACTION);
        } else {
            return;
        }
        if (Protocol.LOGIN.equals(action)) {
            String identity = "Guest-" + connection.getId();
            api().login(identity, connection);
            api().getPlayerByIdentity(identity)
                    .ifPresent(player -> board.welcome(player, message instanceof MsgPackMap));
        }
    }
}
