// Nature recordings played with the Web Audio API, grouped by moment in modeling/sounds.json
// (pickup, wrong, correct, fly, celebrate, transition). A specimen can replace any moment's clips.
// See the README for sources and licenses.

import sharedSounds from "../../modeling/sounds.json";

const masterVolume = 0.8;
const musicVolume = 0.19;
const rand = (a, b) => a + Math.random() * (b - a);
const audioUrl = (name) => `${import.meta.env.BASE_URL}audio/${name}`;

export class GameAudio {
  /** @param {Record<string, string[]>} sounds Clips by moment that replace the shared ones. */
  constructor(sounds = {}) {
    this.enabled = true;
    this.music = new Audio();
    this.music.loop = true;
    this.music.preload = "none";
    this.playing = new Set();
    this.generation = 0;
    this.last = {};
    const files = new Map(); // url -> Promise<ArrayBuffer | null>
    const load = (url) => {
      if (!files.has(url))
        files.set(
          url,
          fetch(url)
            .then((response) => (response.ok ? response.arrayBuffer() : null))
            .catch(() => null),
        );
      return files.get(url);
    };
    this.files = Object.fromEntries(
      Object.entries({ ...sharedSounds, ...sounds })
        .filter(([event]) => !event.startsWith("_"))
        .map(([event, names]) => [event, names.map((name) => load(audioUrl(name)))]),
    );
  }

  /** Browsers only allow audio after a tap or click, so call this from a pointer event. */
  unlock() {
    if (navigator.userActivation?.hasBeenActive === false) return;
    if (!this.context) {
      const context = new AudioContext();
      this.context = context;
      this.master = context.createGain();
      this.master.gain.value = masterVolume;
      this.master.connect(context.destination);
      this.musicGain = context.createGain();
      this.musicGain.gain.value = musicVolume;
      context.createMediaElementSource(this.music).connect(this.musicGain);
      this.musicGain.connect(context.destination);
      const decoded = new Map();
      const decode = (file) => {
        if (!decoded.has(file))
          decoded.set(
            file,
            file
              .then((data) => data && context.decodeAudioData(data))
              .catch(() => null),
          );
        return decoded.get(file);
      };
      // event -> Promise<AudioBuffer[]>
      this.clips = Object.fromEntries(
        Object.entries(this.files).map(([event, list]) => [
          event,
          Promise.all(list.map(decode)).then((buffers) => buffers.filter(Boolean)),
        ]),
      );
    }
    return this.context.state === "running"
      ? Promise.resolve()
      : this.context.resume().catch(() => {});
  }

  /** Play one clip for a moment, slightly re-pitched so repeats don't sound identical. */
  async play(event, { gain = 1, when = 0, offset = 0, pitch = 0.06, duck = false } = {}) {
    if (!this.enabled) return;
    const resume = this.unlock();
    if (!resume) return;
    const context = this.context;
    const generation = this.generation;
    const start = context.currentTime + when;
    const [list] = await Promise.all([this.clips[event], resume]);
    if (
      !list?.length ||
      generation !== this.generation ||
      context.state !== "running"
    )
      return;
    // With a choice of clips, don't play the same one twice in a row.
    let index = (Math.random() * list.length) | 0;
    if (list.length > 1 && index === this.last[event])
      index = (index + 1) % list.length;
    this.last[event] = index;
    const source = context.createBufferSource();
    const level = context.createGain();
    source.buffer = list[index];
    source.playbackRate.value = rand(1 - pitch, 1 + pitch);
    level.gain.value = gain;
    source.connect(level).connect(this.master);
    this.playing.add(source);
    source.onended = () => {
      this.playing.delete(source);
      source.disconnect();
      level.disconnect();
    };
    const playAt = Math.max(context.currentTime, start);
    if (duck) {
      // Any soundtrack steps back while the animal sings.
      const music = this.musicGain.gain;
      music.cancelScheduledValues(context.currentTime);
      music.setTargetAtTime(0.038, Math.max(context.currentTime, playAt - 0.18), 0.05);
      music.setTargetAtTime(musicVolume, playAt + source.buffer.duration, 0.16);
    }
    source.start(playAt, offset);
  }

  pickup() {
    this.play("pickup", { gain: 0.55, pitch: 0.12 });
  }

  wrong() {
    this.play("wrong", { gain: 0.6 });
  }

  /** The animal's own sound, then the "fly" sound as the word floats to its spot. */
  correct() {
    this.play("correct", { gain: 0.9 });
    this.play("fly", { gain: 0.9, when: 0.25 });
  }

  celebrate() {
    this.play("celebrate", { gain: 1, pitch: 0, duck: true });
    this.play("fly", { gain: 0.8, when: 0.1 });
    this.play("fly", { gain: 0.6, when: 1.4 });
  }

  /** Plays while the picture changes, with the animal's sound as the new picture settles. */
  transition(seconds = 5) {
    this.play("transition", { gain: 0.9, pitch: 0 });
    this.play("correct", { gain: 0.8, when: Math.max(0, seconds - 0.8) });
  }

  stopCues() {
    this.generation++;
    for (const source of this.playing) source.stop();
    this.playing.clear();
    if (this.musicGain) {
      const now = this.context.currentTime;
      this.musicGain.gain.cancelScheduledValues(now);
      this.musicGain.gain.setTargetAtTime(musicVolume, now, 0.08);
    }
  }

  playMusic(track) {
    this.unlock();
    if (track !== this.track) {
      this.track = track;
      this.music.src = audioUrl(`${track}.mp3`);
    }
    return this.music.play();
  }
}
