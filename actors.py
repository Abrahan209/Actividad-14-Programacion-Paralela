import json
import pykka

# ===============================
# Definición de Actores
# ===============================

class WorkerActor(pykka.ThreadingActor):
    def on_receive(self, message):
        if message.get("fail"):
            raise Exception("Error simulado en Worker")
        numeros = message.get("numeros", [])
        return sum(numeros)

class SupervisorActor(pykka.ThreadingActor):
    def __init__(self):
        super().__init__()
        self.worker = WorkerActor.start()

    def on_receive(self, message):
        try:
            return self.worker.ask(message, timeout=5)
        except Exception as e:
            print(f"[Supervisor] Reiniciando worker: {e}")
            self.worker.stop()
            self.worker = WorkerActor.start()
            return self.worker.ask(message, timeout=5)

# ===============================
# Simulación de AWS Lambda Handler
# ===============================

supervisor = SupervisorActor.start()

def handler(event, context):
    try:
        body = json.loads(event["body"])
        numeros = body.get("numeros", [])
        fail = body.get("fail", False)

        resultado = supervisor.ask({"numeros": numeros, "fail": fail}, timeout=5)

        return {
            "statusCode": 200,
            "body": json.dumps({"resultado": resultado})
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }

# ===============================
# Pruebas locales
# ===============================
if __name__ == "__main__":
    # Ejecución normal
    print(handler({"body": '{"numeros":[1,2,3,4]}'}, None))

    # Ejecución con fallo intencional
    print(handler({"body": '{"numeros":[1,2,3,4], "fail": true}'}, None))
