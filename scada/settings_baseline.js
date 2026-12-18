module.exports = {
    flowFile: 'flows.json',
    flowFilePretty: true,
    uiPort: process.env.PORT || 1880,
    uiHost: "0.0.0.0",
    diagnostics: {
        enabled: true,
        ui: true
    },
    runtimeState: {
        enabled: false,
        ui: false
    },
    logging: {
        console: {
            level: "info",
            metrics: false,
            audit: true
        }
    },
    editorTheme: {
        page: {
            title: "ICS SCADA Control Center - Node-RED"
        },
        header: {
            title: "ICS SCADA Server (VM1 - 10.10.50.10)"
        }
    },
    ui: {
        path: "ui"
    }
};
