const socket = io();
const $ = id => document.getElementById(id);
let wordData = null, wordStart = null, selectedCells = [], memoryOpen = [], memoryLocked = false;

function escapeHtml(text) { const element = document.createElement("div"); element.textContent = text; return element.innerHTML; }
function renderRanking(state) {
  $("scores").innerHTML = state.players.map((player, index) => `<li><span><b>${index + 1}.</b> ${escapeHtml(player.name)}<small>${player.correct} justas · ${player.attempts} intentos</small></span><strong>${player.score} pts</strong></li>`).join("");
  $("player-count").textContent = `${state.players.length} persona${state.players.length === 1 ? "" : "s"} en el ranking`;
}
function hideGames() { ["word-search", "memory-game", "finished"].forEach(id => $(id).classList.add("hidden")); }
function disableOptions() { document.querySelectorAll(".option").forEach(button => button.disabled = true); }
function showQuestion(question) {
  hideGames(); $("reflection").classList.add("hidden");
  $("round").textContent = `Dilema ${question.number} de ${question.total}`;
  $("question-text").textContent = question.text; $("idea").textContent = question.idea;
  $("options").innerHTML = question.options.map((option, index) => `<button class="option" data-choice="${index}">${escapeHtml(option)}</button>`).join("");
  document.querySelectorAll(".option").forEach(button => button.onclick = () => { disableOptions(); socket.emit("answer", { choice: Number(button.dataset.choice) }); });
}
function showResult(result) {
  disableOptions(); $("reflection").classList.remove("hidden");
  $("feedback").textContent = result.correct ? "¡Decisión justa! Sumaste 10 puntos." : "Esta opción necesita revisarse.";
  $("feedback").className = result.correct ? "good" : "bad";
  $("correct-answer").textContent = `La mejor respuesta era: ${result.correct_option}`; $("explanation").textContent = result.explanation;
}
function cellsBetween(start, end, cells) {
  const dr = end.row - start.row, dc = end.col - start.col;
  if (!(dr === 0 || dc === 0 || Math.abs(dr) === Math.abs(dc))) return [];
  const sr = Math.sign(dr), sc = Math.sign(dc), length = Math.max(Math.abs(dr), Math.abs(dc));
  return Array.from({length: length + 1}, (_, i) => cells.find(cell => cell.row === start.row + i * sr && cell.col === start.col + i * sc));
}
function clearWordSelection() { document.querySelectorAll(".letter.selected").forEach(cell => cell.classList.remove("selected")); selectedCells = []; wordStart = null; }
function showWordSearch(data) {
  wordData = data; hideGames(); $("reflection").classList.add("hidden"); $("options").innerHTML = "";
  $("round").textContent = "Juego 1 de 2"; $("question-text").textContent = "Encuentra las palabras relacionadas con la justicia"; $("idea").textContent = "Cada palabra vale 5 puntos. Los intentos también quedan registrados.";
  $("word-search").classList.remove("hidden"); $("word-feedback").textContent = "";
  $("memory-start").classList.add("hidden");
  $("word-list").innerHTML = data.words.map(word => `<span id="word-${word}" class="word-chip">${word === "ETICA" ? "ÉTICA" : word}</span>`).join("");
  const cells = [], grid = $("letter-grid"); grid.innerHTML = "";
  data.grid.forEach((line, row) => line.forEach((letter, col) => { const button = document.createElement("button"); button.className = "letter"; button.textContent = letter; const cell = {row, col, letter, button}; cells.push(cell); grid.appendChild(button); button.onclick = () => {
    if (!wordStart) { clearWordSelection(); wordStart = cell; selectedCells = [cell]; button.classList.add("selected"); return; }
    selectedCells = cellsBetween(wordStart, cell, cells); if (!selectedCells.length) { clearWordSelection(); return; }
    selectedCells.forEach(item => item.button.classList.add("selected"));
    const forwards = selectedCells.map(item => item.letter).join(""), backwards = forwards.split("").reverse().join("");
    socket.emit("word_attempt", {word: data.words.includes(forwards) ? forwards : (data.words.includes(backwards) ? backwards : "INVALIDO")});
  }; }));
}
function showMemory(data) {
  hideGames(); $("memory-game").classList.remove("hidden"); $("round").textContent = "Juego 2 de 2"; $("question-text").textContent = "Une cada valor con su significado"; $("idea").textContent = "Cada pareja correcta vale 5 puntos.";
  const cards = [];
  Object.entries(data.pairs).forEach(([id, pair]) => { cards.push({id, text: pair[0]}, {id, text: pair[1]}); });
  cards.sort(() => Math.random() - .5); const grid = $("memory-grid"); grid.innerHTML = ""; memoryOpen = []; memoryLocked = false;
  cards.forEach(card => { const button = document.createElement("button"); button.className = "memory-card"; button.dataset.id = card.id; button.dataset.text = card.text; button.textContent = "?"; grid.appendChild(button); button.onclick = () => {
    if (memoryLocked || button.classList.contains("matched") || memoryOpen.includes(button)) return;
    button.textContent = card.text; button.classList.add("open"); memoryOpen.push(button);
    if (memoryOpen.length === 2) { memoryLocked = true; const same = memoryOpen[0].dataset.id === memoryOpen[1].dataset.id; socket.emit("memory_attempt", {pair_id: same ? memoryOpen[0].dataset.id : "INVALIDO"}); }
  }; });
}

$("join").onclick = () => socket.emit("join_game", {name: $("name").value.trim()});
$("name").addEventListener("keydown", event => { if (event.key === "Enter") $("join").click(); });
$("next").onclick = () => socket.emit("next_question");
$("memory-start").onclick = () => socket.emit("start_memory");
socket.on("error_message", message => $("error").textContent = message);
socket.on("joined", data => { $("welcome").classList.add("hidden"); $("game").classList.remove("hidden"); $("welcome-player").textContent = `Participante: ${data.player}`; renderRanking(data.ranking); if (data.question) showQuestion(data.question); if (data.finished) $("finished").classList.remove("hidden"); });
socket.on("ranking_update", renderRanking); socket.on("question", showQuestion); socket.on("answer_result", showResult); socket.on("word_search", showWordSearch); socket.on("memory_game", showMemory);
socket.on("word_result", result => { if (result.found) { $("word-feedback").textContent = `¡Encontraste ${result.word}! +5 puntos`; $("word-feedback").className = "good"; $("word-" + result.word)?.classList.add("done"); selectedCells.forEach(cell => { cell.button.classList.remove("selected"); cell.button.classList.add("found"); }); } else { $("word-feedback").textContent = "Esa selección no forma una palabra de la lista. Intenta otra vez."; $("word-feedback").className = "bad"; } clearWordSelection(); if (result.complete) { $("word-feedback").textContent = "¡Completaste la sopa de letras!"; $("memory-start").classList.remove("hidden"); } });
socket.on("memory_result", result => { if (result.found) { memoryOpen.forEach(button => { button.classList.remove("open"); button.classList.add("matched"); }); $("memory-feedback").textContent = "¡Pareja correcta! +5 puntos"; } else { $("memory-feedback").textContent = "No forman pareja. Recuerda dónde estaban."; setTimeout(() => memoryOpen.forEach(button => { button.textContent = "?"; button.classList.remove("open"); }), 650); } memoryOpen = []; memoryLocked = false; });
socket.on("game_finished", ranking => { disableOptions(); hideGames(); $("finished").classList.remove("hidden"); $("question-text").textContent = "¡Terminaste todos los juegos!"; $("idea").textContent = "La justicia se construye con respeto, equidad y decisiones informadas."; renderRanking(ranking); });
