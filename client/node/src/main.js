const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const fs = require('fs');

let authWindow;
let mainWindow;
let userRequestedQuit = false;

// Configuração servidor
let serverConfig = {
    host: '127.0.0.1',
    port: 8888
};

function loadConfig() {
    const configPath = path.join(__dirname, '..', 'config.json');
    try {
        if (fs.existsSync(configPath)) {
            const configData = fs.readFileSync(configPath, 'utf8');
            const config = JSON.parse(configData);
            serverConfig.host = config.server_host || '127.0.0.1';
            serverConfig.port = config.server_port || 8888;
            console.log(`[Main] Configuração carregada: http://${serverConfig.host}:${serverConfig.port}`);
        }
    } catch (err) {
        console.error('[Main] Erro ao ler config.json:', err.message);
    }
}

function createAuthWindow() {
    if (authWindow) return;
    authWindow = new BrowserWindow({
        width: 400, height: 600, resizable: false,
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            nodeIntegration: false,
            contextIsolation: true,
            sandbox: false 
        }
    });
    authWindow.loadFile(path.join(__dirname, 'views', 'auth.html'));
    authWindow.on('closed', () => { authWindow = null; });
}

function createMainWindow() {
    if (mainWindow) return;
    mainWindow = new BrowserWindow({
        width: 800, height: 600, minWidth: 800, minHeight: 600,
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            nodeIntegration: false,
            contextIsolation: true,
            sandbox: false 
        }
    });
    mainWindow.maximize();
    mainWindow.loadFile(path.join(__dirname, 'views', 'main.html'));
    mainWindow.on('closed', () => { mainWindow = null; });
}

app.whenReady().then(() => {
    loadConfig();
    createAuthWindow();

    app.on('activate', () => {
        if (BrowserWindow.getAllWindows().length === 0) createAuthWindow();
    });
});

ipcMain.handle('get-server-config', () => {
    return serverConfig;
});

ipcMain.on('login-success', () => {
    if (authWindow) { authWindow.close(); authWindow = null; }
    createMainWindow();
});

ipcMain.on('quit-app', () => {
    userRequestedQuit = true;
    app.quit();
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') app.quit();
});