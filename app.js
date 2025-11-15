// app.js - Servidor base do AutomaniaJarvis

const express = require('express');
const cors = require('cors');
require('dotenv').config();

const app = express();

// Middleware
app.use(cors());
app.use(express.json());

// Porta (Railway injeta via env)
const PORT = process.env.PORT || 8080;

// Rota de healthcheck (usada pra saber se tá vivo)
app.get('/healthz', (req, res) => {
  res.json({ ok: true, name: 'AutomaniaJarvis', env: process.env.NODE_ENV || 'dev' });
});

// Rota principal (pode virar painel depois)
app.get('/', (req, res) => {
  res.send(`
    <html>
      <head><title>AutomaniaJarvis</title></head>
      <body style="font-family: sans-serif; background: #050816; color: #f5f5f5;">
        <h1>🚀 AutomaniaJarvis online</h1>
        <p>Se você está vendo isso, o container na Railway subiu bonitinho.</p>
        <p>Healthcheck em <code>/healthz</code>.</p>
      </body>
    </html>
  `);
});

// Sobe o servidor
app.listen(PORT, () => {
  console.log(`AutomaniaJarvis ouvindo na porta ${PORT}`);
});
