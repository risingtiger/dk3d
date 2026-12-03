const $ = (id) => document.getElementById(id);

/** The game sounds switch, the soundtrack player, and the full screen switch. */
export function bindViewOptions(audio) {
  const sounds = $("game-sounds");
  sounds.onclick = () => {
    audio.enabled = !audio.enabled;
    sounds.setAttribute("aria-pressed", audio.enabled);
    if (audio.enabled) audio.unlock();
    else audio.stopCues();
  };
  bindMusic(audio);
  bindFullscreen();
}

function bindMusic(audio) {
  const play = $("music-play");
  const track = $("soundtrack");
  const playlist = Array.from($("nature-playlist").children);
  const status = $("music-status");
  const showState = () => {
    const playing = !audio.music.paused;
    play.textContent = playing ? "Pause" : "Play";
    play.setAttribute("aria-label", playing ? "Pause music" : "Play music");
  };
  const start = () => {
    status.textContent = "";
    audio.music.loop = !playlist.includes(track.selectedOptions[0]);
    const playing = audio.playMusic(track.value);
    showState();
    playing.catch((error) => {
      if (error.name === "AbortError") return;
      status.textContent = "Could not play music. Try again.";
      showState();
    });
  };
  audio.music.addEventListener("play", showState);
  audio.music.addEventListener("pause", showState);
  audio.music.addEventListener("ended", () => {
    const index = playlist.indexOf(track.selectedOptions[0]);
    if (index < 0 || !audio.music.ended) return;
    track.value = playlist[(index + 1) % playlist.length].value;
    start();
  });
  play.onclick = () => {
    if (audio.music.paused) start();
    else audio.music.pause();
  };
  track.onchange = () => {
    if (!audio.music.paused) start();
  };
}

function bindFullscreen() {
  const button = $("fullscreen");
  button.hidden = !document.fullscreenEnabled;
  button.onclick = async () => {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  };
  document.addEventListener("fullscreenchange", () => {
    const active = Boolean(document.fullscreenElement);
    button.setAttribute("aria-pressed", active);
    button.querySelector("span").textContent = active ? "Exit full screen" : "Full screen";
  });
}
