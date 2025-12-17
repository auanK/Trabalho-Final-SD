const { contextBridge, ipcRenderer } = require('electron');
const path = require('path');

// --- Lógica do Addon c++ ---
let voipClientInstance = null;
try {
    const addonPath = path.resolve(__dirname, '../voip_addon.node');
    const fs = require('fs');
    if (fs.existsSync(addonPath)) {
        const voipAddon = require(addonPath);
        voipClientInstance = new voipAddon.VoipClient();
        console.log("[Preload] Addon VoIP carregado.");
    } else {
        console.warn("[Preload] Addon VoIP não encontrado (Áudio desativado).");
    }
} catch (e) {
    console.warn("[Preload] Erro ao carregar Addon VoIP:", e.message);
}

contextBridge.exposeInMainWorld('voip', {
    startCall: (options, callback) => {
        if (!voipClientInstance) return { success: false, error: "Addon não carregado" };
        try {
            voipClientInstance.start(options, callback);
            return { success: true };
        } catch (e) {
            return { success: false, error: e.message };
        }
    },
    stopCall: () => {
        if (!voipClientInstance) return { success: false, error: "Addon não carregado" };
        try {
            voipClientInstance.stop();
            return { success: true };
        } catch (e) {
            return { success: false, error: e.message };
        }
    }
});

contextBridge.exposeInMainWorld('api', {
    // Função genérica para chamar a REST API
    httpRequest: async (endpoint, method = 'GET', body = null, token = null) => {
        // 1. Pega config do main process
        const config = await ipcRenderer.invoke('get-server-config');
        const baseUrl = `http://${config.host}:${config.port}`;
        
        // 2. Prepara headers
        const headers = { 'Content-Type': 'application/json' };
        if (token) {
            headers['token'] = token; 
        }

        const options = { method, headers };
        if (body && method !== 'GET') {
            options.body = JSON.stringify(body);
        }

        try {
            const response = await fetch(`${baseUrl}${endpoint}`, options);
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.detail || data.message || 'Erro desconhecido');
            }
            return data;
        } catch (error) {
            console.error(`Erro na requisição ${endpoint}:`, error);
            throw error;
        }
    },

    send: (channel, data) => {
        const validChannels = ['login-success', 'quit-app'];
        if (validChannels.includes(channel)) ipcRenderer.send(channel, data);
    }
});