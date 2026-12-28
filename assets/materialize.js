export const recipes = {
    studio: {
        title: 'Grid Studio', packageName: 'dev.tenio.studio', skill: 'tenio-libgdx-applications',
        action: 'Click a tile to paint or erase',
        description: 'A collaborative pixel workspace. Paint and erase tiles on the same board from desktop and web.',
        next: 'Add a palette command and a bounded undo history. Decide how undo interacts with other users’ edits.'
    },
    relay: {
        title: 'Checkpoint Relay', packageName: 'dev.tenio.relay', skill: 'tenio-libgdx-games',
        action: 'Click the next checkpoint in reading order',
        description: 'A cooperative checkpoint game. Everyone can advance the shared runner by one tile, in order. The final tile loops back to the beginning.',
        next: 'Add authoritative round phases, a finish timer, and a score. Verify that simultaneous clicks cannot skip checkpoints.'
    },
    lab: {
        title: 'Connection Lab', packageName: 'dev.tenio.lab', skill: 'tenio-libgdx-development',
        action: 'Click a tile to toggle a signal',
        description: 'A small protocol playground. Toggle signals and observe committed revisions across desktop Zero and web MessagePack.',
        next: 'Add a ping/echo command and display round-trip time. Exercise disconnects, malformed messages, and local queue rejection.'
    }
};


export function slugify(name) {
    return name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}


/** Materializes the selected recipe and server runtime into project-relative starter files. */
export function materialize(manifest, selected, runtimeKey, title, javaPackage) {
    const runtime = manifest.runtimes[runtimeKey];
    const recipe = recipes[selected];
    const slug = slugify(title);
    const values = {
        TITLE: title, SLUG: slug, PACKAGE: javaPackage, PACKAGE_PATH: javaPackage.replaceAll('.', '/'),
        MODE: selected, ACTION: recipe.action, DESCRIPTION: recipe.description, SKILL: recipe.skill,
        ...runtime.tokens
    };
    const fill = text => text.replace(/@([A-Z_]+)@/g, (token, key) => {
        if (key in runtime.tokens) {
            return runtime.tokens[key].replace(/@([A-Z_]+)@/g, (nested, field) => values[field] ?? nested);
        }
        return values[key] ?? token;
    });
    const project = Object.fromEntries(Object.entries({ ...manifest.project, ...runtime.files }).map(([path, content]) =>
        [fill(path), path.endsWith('/msgpack.min.js') ? content : fill(content)]));
    for (const [path, content] of Object.entries(manifest.skills[recipe.skill])) {
        project['.agents/skills/' + recipe.skill + '/' + path] = content;
    }
    for (const [path, content] of Object.entries(manifest.references)) {
        project['guides/' + path] = content;
    }
    project['SKILL.md'] = manifest.skills[recipe.skill]['SKILL.md'];
    for (const [path, content] of Object.entries(manifest.skills[recipe.skill])) {
        if (path.startsWith('references/') || path.startsWith('assets/')) {
            project[path] = content;
        }
    }
    project['BUILD-WITH-AI.md'] = '# Build further with your coding agent\n\n'
        + 'Provide `AGENTS.md`, `SKILL.md`, and the relevant project files to your model. '
        + 'These are plain Markdown files. Open the linked references or attach them when the model cannot read your filesystem.\n\n'
        + '## Copy this request\n\n'
        + '> Read AGENTS.md and SKILL.md. Inspect the source and run the starter. '
        + recipe.next + ' Keep the selected ' + runtime.tokens.SERVER_RUNTIME + ' server mode. Preserve desktop Zero and web WebSocket/MessagePack. '
        + 'Run Maven validation and verify the change with both clients.\n';
    return Object.fromEntries(Object.entries(project).map(([path, content]) => [slug + '/' + path, content]));
}
