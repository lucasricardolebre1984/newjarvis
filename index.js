import express from "express";
import cors from "cors";
import "dotenv/config";
import Redis from "ioredis";

const app = express();
app.use(cors());
app.use(express.json());

const PORT = process.env.PORT || 3030;
const REDIS_URL = process.env.REDIS_URL;

async function start() {
  try {
    console.log("Conectando ao Redis...");
    const redis = new Redis(REDIS_URL, {
      lazyConnect: true,
      connectTimeout: 10000,
      maxRetriesPerRequest: 2,
    });

    await redis.connect();
    console.log("Redis conectado com sucesso.");

    app.get("/", (_req, res) => {
      res.send(`<h1>Automania Jarvis</h1><p>Servidor online e Redis OK ✅</p>`);
    });

    app.listen(PORT, () => {
      console.log(`Servidor ouvindo em http://localhost:${PORT}`);
    });
  } catch (err) {
    console.error("Erro ao conectar no Redis:", err.message);
  }
}

start();
