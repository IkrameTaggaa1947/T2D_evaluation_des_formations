from fastapi import FastAPI
import uvicorn

print("=" * 50)
print("🚀 DÉMARRAGE DU TEST")
print("=" * 50)

app = FastAPI()

@app.get("/")
def home():
    return {"message": "ça marche !"}

@app.get("/test")
def test():
    return {"status": "OK", "test": "réussi"}

print("✅ Application créée avec succès")

if __name__ == "__main__":
    print("🔥 Lancement d'uvicorn...")
    uvicorn.run(app, host="127.0.0.1", port=8000)
    print("🛑 Serveur arrêté")