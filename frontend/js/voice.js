/**
 * Voice — Web Speech API wrapper cho pose session voice feedback.
 *
 * Default: OFF (user opt-in qua icon 🔊). Lưu state qua localStorage.
 * Tiếng Việt qua lang="vi-VN" — chất lượng phụ thuộc OS/browser.
 *
 * Public API:
 *   Voice.enabled          - bool
 *   Voice.toggle()         - bật/tắt
 *   Voice.speak(text)      - đọc text (low priority, không cancel)
 *   Voice.countRep(n)      - đọc số rep (high priority, cancel cái cũ)
 *   Voice.warn(text)       - cảnh báo form sai (high priority + debounce 3s)
 */
(function (global) {
  const STORAGE_KEY = "posefit_voice_on";
  const DEFAULT_LANG = "vi-VN";

  function isSupported() {
    return typeof window !== "undefined" &&
           typeof window.SpeechSynthesisUtterance !== "undefined" &&
           typeof window.speechSynthesis !== "undefined";
  }

  let _enabled = localStorage.getItem(STORAGE_KEY) === "1";
  const _warnHistory = new Map();   // text → last spoken timestamp

  function _speak(text, opts) {
    if (!_enabled || !isSupported() || !text) return;
    const u = new SpeechSynthesisUtterance(text);
    u.lang = (opts && opts.lang) || DEFAULT_LANG;
    u.rate = (opts && opts.rate) || 1.1;
    u.pitch = (opts && opts.pitch) || 1.0;
    u.volume = 1.0;

    if (opts && opts.priority === "high") {
      // Hủy queue cũ để phát ngay
      window.speechSynthesis.cancel();
    }
    window.speechSynthesis.speak(u);
  }

  const Voice = {
    get enabled() { return _enabled; },

    isSupported,

    toggle() {
      _enabled = !_enabled;
      localStorage.setItem(STORAGE_KEY, _enabled ? "1" : "0");
      if (_enabled) {
        _speak("Đã bật giọng nói", { priority: "high" });
      } else {
        if (isSupported()) window.speechSynthesis.cancel();
      }
      return _enabled;
    },

    setEnabled(v) {
      _enabled = !!v;
      localStorage.setItem(STORAGE_KEY, _enabled ? "1" : "0");
    },

    speak(text, opts) {
      _speak(text, opts || {});
    },

    /** Đọc số rep — gọn, ưu tiên cao. */
    countRep(n) {
      _speak(String(n), { priority: "high", rate: 1.3 });
    },

    /** Cảnh báo form sai — debounce 3s mỗi message để không spam. */
    warn(text) {
      if (!text) return;
      const now = Date.now();
      const last = _warnHistory.get(text) || 0;
      if (now - last < 3000) return;
      _warnHistory.set(text, now);
      _speak(text, { priority: "high", rate: 1.0 });
    },

    /** Stop và clear queue. */
    cancel() {
      if (isSupported()) window.speechSynthesis.cancel();
    },
  };

  global.Voice = Voice;
})(window);
