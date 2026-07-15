import os
import random
from threading import Lock

from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "cambia-esta-clave")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

lock = Lock()
players = {}
sessions = {}

QUESTIONS = [
    {
        "text": "Andrea reservó primero el computador, pero Mateo tiene una entrega urgente hoy. ¿Qué solución es más justa?",
        "options": ["Dárselo a Andrea sin escuchar a Mateo.", "Buscar otra opción para Mateo o acordar un turno, respetando la reserva.", "Quitarles el computador a los dos."],
        "correct": 1,
        "explanation": "La justicia escucha a las dos personas: respeta las reglas, pero también busca atender una necesidad urgente sin dejar a nadie atrás.",
        "idea": "Imparcialidad: decidir con razones, no por preferencia personal.",
    },
    {
        "text": "Una integrante hizo gran parte del trabajo de equipo, pero todos recibirán la misma nota. ¿Qué sería justo hacer?",
        "options": ["Reconocer las contribuciones y hablar con el docente usando hechos.", "Acusar a los demás delante del curso sin escucharlos.", "No decir nada aunque el reparto sea injusto."],
        "correct": 0,
        "explanation": "Ser justo es reconocer el esfuerzo y buscar una solución mediante diálogo respetuoso y evidencias.",
        "idea": "Responsabilidad: cada persona debe responder por su aporte.",
    },
    {
        "text": "Una estudiante con movilidad reducida no puede usar la única entrada permitida por una regla. ¿Qué decisión es más justa?",
        "options": ["Mantener la regla aunque no pueda entrar.", "Crear una adaptación para que pueda acceder en igualdad de condiciones.", "Pedirle que no asista a clase."],
        "correct": 1,
        "explanation": "La equidad ofrece los apoyos necesarios para que todas las personas puedan participar y ejercer sus derechos.",
        "idea": "Equidad: dar los apoyos necesarios, no tratar a todos de forma idéntica.",
    },
    {
        "text": "Escuchas un rumor sobre un compañero y varias personas quieren castigarlo. ¿Qué corresponde hacer?",
        "options": ["Castigarlo de inmediato para dar ejemplo.", "Verificar los hechos y escuchar su versión antes de decidir.", "Compartir el rumor para que todos opinen."],
        "correct": 1,
        "explanation": "Nadie debe ser juzgado por rumores. Una decisión justa se basa en información comprobable y en escuchar a las partes.",
        "idea": "Debido proceso: escuchar y revisar los hechos antes de sancionar.",
    },
]

WORD_SEARCH_WORDS = ["IMPARCIALIDAD", "RESPETO", "EQUIDAD", "IGUALDAD", "DERECHOS", "ETICA"]
MEMORY_PAIRS = {
    "equidad": ("EQUIDAD", "Dar apoyos según las necesidades para participar en igualdad."),
    "respeto": ("RESPETO", "Reconocer la dignidad y escuchar a las demás personas."),
    "derechos": ("DERECHOS", "Protecciones que corresponden a todas las personas."),
    "imparcialidad": ("IMPARCIALIDAD", "Decidir con hechos y sin favoritismos."),
}


def create_word_grid():
    size = 20
    directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    for _ in range(100):
        grid = [[None] * size for _ in range(size)]
        placed = 0
        for word in sorted(WORD_SEARCH_WORDS, key=len, reverse=True):
            choices = []
            for row in range(size):
                for col in range(size):
                    for dr, dc in directions:
                        end_row, end_col = row + (len(word) - 1) * dr, col + (len(word) - 1) * dc
                        if not (0 <= end_row < size and 0 <= end_col < size):
                            continue
                        cells = [(row + i * dr, col + i * dc) for i in range(len(word))]
                        if all(grid[r][c] in (None, letter) for (r, c), letter in zip(cells, word)):
                            choices.append(cells)
            if not choices:
                break
            cells = random.choice(choices)
            for (row, col), letter in zip(cells, word):
                grid[row][col] = letter
            placed += 1
        if placed == len(WORD_SEARCH_WORDS):
            alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            return [[letter or random.choice(alphabet) for letter in row] for row in grid]
    raise RuntimeError("No fue posible crear la sopa de letras")


WORD_GRID = create_word_grid()


def active_question(player):
    if player["question_index"] >= len(QUESTIONS) or player["answered"]:
        return None
    item = QUESTIONS[player["question_index"]]
    return {"text": item["text"], "options": item["options"], "number": player["question_index"] + 1, "total": len(QUESTIONS), "idea": item["idea"]}


def ranking_state():
    ordered = sorted(players.values(), key=lambda player: (-player["score"], -player["correct"], player["name"].lower()))
    return {"players": [{"name": player["name"], "score": player["score"], "correct": player["correct"], "attempts": player["attempts"]} for player in ordered]}


def broadcast_ranking():
    socketio.emit("ranking_update", ranking_state())


@app.get("/")
def index():
    return render_template("index.html")


@socketio.on("join_game")
def join_game(data):
    name = str(data.get("name", "")).strip()[:24]
    if not name:
        emit("error_message", "Escribe tu nombre para entrar.")
        return
    key = name.casefold()
    with lock:
        if key not in players:
            players[key] = {"name": name, "score": 0, "correct": 0, "attempts": 0, "question_index": 0, "answered": False, "stage": "quiz", "words": [], "pairs": []}
        sessions[request.sid] = key
        player = players[key]
        state, question = ranking_state(), active_question(player)
    emit("joined", {"player": player["name"], "ranking": state, "question": question, "stage": player["stage"], "finished": player["stage"] == "finished"})
    if player["stage"] == "words":
        emit("word_search", {"grid": WORD_GRID, "words": WORD_SEARCH_WORDS})
    elif player["stage"] == "memory":
        emit("memory_game", {"pairs": MEMORY_PAIRS})
    broadcast_ranking()


@socketio.on("answer")
def answer(data):
    try:
        choice = int(data.get("choice"))
    except (TypeError, ValueError):
        return
    with lock:
        key = sessions.get(request.sid)
        player = players.get(key)
        question = active_question(player) if player else None
        if not question or choice not in range(len(question["options"])):
            return
        item = QUESTIONS[player["question_index"]]
        player["answered"] = True
        player["attempts"] += 1
        correct = choice == item["correct"]
        if correct:
            player["score"] += 10
            player["correct"] += 1
        result = {"correct": correct, "correct_option": item["options"][item["correct"]], "explanation": item["explanation"], "idea": item["idea"]}
    emit("answer_result", result)
    broadcast_ranking()


@socketio.on("next_question")
def next_question():
    with lock:
        key = sessions.get(request.sid)
        player = players.get(key)
        if not player or not player["answered"]:
            return
        player["question_index"] += 1
        player["answered"] = False
        if player["question_index"] >= len(QUESTIONS):
            player["stage"] = "words"
            question = None
        else:
            question = active_question(player)
    if not question:
        emit("word_search", {"grid": WORD_GRID, "words": WORD_SEARCH_WORDS})
    else:
        emit("question", question)


@socketio.on("word_attempt")
def word_attempt(data):
    word = str(data.get("word", "")).upper()
    with lock:
        player = players.get(sessions.get(request.sid))
        if not player or player["stage"] != "words":
            return
        player["attempts"] += 1
        found = word in WORD_SEARCH_WORDS and word not in player["words"]
        if found:
            player["words"].append(word)
            player["score"] += 5
        complete = len(player["words"]) == len(WORD_SEARCH_WORDS)
        if complete:
            player["stage"] = "memory"
    emit("word_result", {"word": word, "found": found, "complete": complete})
    broadcast_ranking()


@socketio.on("start_memory")
def start_memory():
    player = players.get(sessions.get(request.sid))
    if player and player["stage"] == "memory":
        emit("memory_game", {"pairs": MEMORY_PAIRS})


@socketio.on("memory_attempt")
def memory_attempt(data):
    pair_id = str(data.get("pair_id", ""))
    with lock:
        player = players.get(sessions.get(request.sid))
        if not player or player["stage"] != "memory":
            return
        player["attempts"] += 1
        found = pair_id in MEMORY_PAIRS and pair_id not in player["pairs"]
        if found:
            player["pairs"].append(pair_id)
            player["score"] += 5
        complete = len(player["pairs"]) == len(MEMORY_PAIRS)
        if complete:
            player["stage"] = "finished"
    emit("memory_result", {"pair_id": pair_id, "found": found, "complete": complete})
    broadcast_ranking()
    if complete:
        emit("game_finished", ranking_state())


@socketio.on("disconnect")
def disconnect():
    sessions.pop(request.sid, None)


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "5000")), allow_unsafe_werkzeug=True)
