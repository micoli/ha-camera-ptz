const PTZ_DIRECTIONS = {
  up_left:    { label: "↖", row: 0, col: 0, zoom: false },
  up:         { label: "▲", row: 0, col: 1, zoom: false },
  up_right:   { label: "↗", row: 0, col: 2, zoom: false },
  left:       { label: "◄", row: 1, col: 0, zoom: false },
  stop:       { label: "◉", row: 1, col: 1, zoom: false, isStop: true },
  right:      { label: "►", row: 1, col: 2, zoom: false },
  down_left:  { label: "↙", row: 2, col: 0, zoom: false },
  down:       { label: "▼", row: 2, col: 1, zoom: false },
  down_right: { label: "↘", row: 2, col: 2, zoom: false },
  zoom_in:    { label: "+", row: 3, col: 0, zoom: true },
  zoom_out:   { label: "−", row: 3, col: 2, zoom: true },
};

const CARD_CSS = `
  :host {
    display: block;
    font-family: var(--primary-font-family, sans-serif);
  }
  ha-card {
    padding: 16px;
  }
  .title {
    font-size: 1rem;
    font-weight: 500;
    color: var(--primary-text-color);
    margin-bottom: 12px;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(3, 52px);
    gap: 4px;
    justify-content: center;
  }
  button {
    width: 52px;
    height: 52px;
    border: none;
    border-radius: 8px;
    background: var(--secondary-background-color, #e8e8e8);
    color: var(--primary-text-color);
    font-size: 1.4rem;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: background 0.1s;
    -webkit-tap-highlight-color: transparent;
    user-select: none;
  }
  button:active,
  button.pressed {
    background: var(--primary-color, #03a9f4);
    color: white;
  }
`;

class PanTiltCameraCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._config = {};
    this._pressedBtn = null;
  }

  setConfig(config) {
    if (!config.camera_name) throw new Error("camera_name is required");
    this._config = {
      camera_name: config.camera_name,
      speed: config.speed ?? 10,
      name: config.name ?? "PTZ Camera",
      show_zoom: config.show_zoom !== false,
    };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
  }

  _render() {
    const shadow = this.shadowRoot;
    shadow.innerHTML = "";

    const style = document.createElement("style");
    style.textContent = CARD_CSS;
    shadow.appendChild(style);

    const card = document.createElement("ha-card");

    const title = document.createElement("div");
    title.className = "title";
    title.textContent = this._config.name;
    card.appendChild(title);

    const directions = Object.entries(PTZ_DIRECTIONS).filter(
      ([, { zoom }]) => !zoom || this._config.show_zoom
    );

    const rows = directions.map(([, { row }]) => row);
    const rowCount = Math.max(...rows) + 1;

    const grid = document.createElement("div");
    grid.className = "grid";
    grid.style.gridTemplateRows = `repeat(${rowCount}, 52px)`;

    for (const [direction, meta] of directions) {
      const { label, row, col } = meta;
      const btn = document.createElement("button");
      btn.textContent = label;
      btn.title = direction.replace("_", " ");
      btn.style.gridRow = row + 1;
      btn.style.gridColumn = col + 1;

      if (meta.isStop) {
        btn.style.fontSize = "1rem";
        btn.style.opacity = "0.6";
        btn.addEventListener("click", (e) => {
          e.preventDefault();
          this._callMove("stop");
        });
      } else {
        const startMove = (e) => {
          e.preventDefault();
          btn.classList.add("pressed");
          this._pressedBtn = btn;
          this._callMove(direction);
        };
        const stopMove = (e) => {
          e.preventDefault();
          if (this._pressedBtn === btn) {
            btn.classList.remove("pressed");
            this._pressedBtn = null;
            this._callMove("stop");
          }
        };
        btn.addEventListener("mousedown", startMove);
        btn.addEventListener("touchstart", startMove, { passive: false });
        btn.addEventListener("mouseup", stopMove);
        btn.addEventListener("mouseleave", stopMove);
        btn.addEventListener("touchend", stopMove);
        btn.addEventListener("touchcancel", stopMove);
      }

      grid.appendChild(btn);
    }

    card.appendChild(grid);
    shadow.appendChild(card);
  }

  _callMove(direction) {
    if (!this._hass) return;
    this._hass.callService("pan_tilt_camera", "move", {
      camera_name: this._config.camera_name,
      direction,
      speed: this._config.speed,
    });
  }

  getCardSize() {
    return this._config.show_zoom ? 4 : 3;
  }

  static getConfigElement() {
    return document.createElement("pan-tilt-camera-card-editor");
  }

  static getStubConfig() {
    return { camera_name: "", speed: 10, name: "PTZ Camera", show_zoom: true };
  }
}

// ── Card Editor ────────────────────────────────────────────────────────────

const EDITOR_CSS = `
  .editor {
    display: flex;
    flex-direction: column;
    gap: 16px;
    padding: 4px 0;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  label {
    font-size: 0.85rem;
    font-weight: 500;
    color: var(--secondary-text-color);
  }
  input[type="text"],
  input[type="number"],
  select {
    width: 100%;
    padding: 8px 10px;
    border: 1px solid var(--divider-color, #e0e0e0);
    border-radius: 6px;
    background: var(--card-background-color, #fff);
    color: var(--primary-text-color);
    font-size: 1rem;
    box-sizing: border-box;
  }
  input[type="text"]:focus,
  input[type="number"]:focus,
  select:focus {
    outline: none;
    border-color: var(--primary-color, #03a9f4);
  }
  select {
    cursor: pointer;
    appearance: auto;
  }
  .toggle-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .toggle-label {
    font-size: 0.95rem;
    color: var(--primary-text-color);
  }
  .toggle {
    position: relative;
    width: 42px;
    height: 24px;
  }
  .toggle input {
    opacity: 0;
    width: 0;
    height: 0;
  }
  .slider-track {
    position: absolute;
    inset: 0;
    background: var(--divider-color, #ccc);
    border-radius: 24px;
    cursor: pointer;
    transition: background 0.2s;
  }
  .slider-track::before {
    content: "";
    position: absolute;
    width: 18px;
    height: 18px;
    left: 3px;
    top: 3px;
    background: white;
    border-radius: 50%;
    transition: transform 0.2s;
  }
  .toggle input:checked + .slider-track {
    background: var(--primary-color, #03a9f4);
  }
  .toggle input:checked + .slider-track::before {
    transform: translateX(18px);
  }
  .hint {
    font-size: 0.75rem;
    color: var(--secondary-text-color);
  }
`;

class PanTiltCameraCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._cameras = null; // null = not yet loaded
  }

  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._fetchCameras();
  }

  async _fetchCameras() {
    try {
      this._cameras = await this._hass.connection.sendMessagePromise({
        type: "pan_tilt_camera/cameras",
      });
    } catch (_) {
      this._cameras = [];
    }
    this._render();
  }

  _fire(config) {
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }

  _render() {
    const shadow = this.shadowRoot;
    shadow.innerHTML = "";

    const style = document.createElement("style");
    style.textContent = EDITOR_CSS;
    shadow.appendChild(style);

    const editor = document.createElement("div");
    editor.className = "editor";

    editor.appendChild(this._cameraSelectField());
    editor.appendChild(this._textField("name", "Card Name", this._config.name ?? "", "PTZ Camera"));
    editor.appendChild(this._numberField("speed", "Speed (1–100)", this._config.speed ?? 10, 1, 100));
    editor.appendChild(this._toggleField("show_zoom", "Show Zoom Buttons", this._config.show_zoom !== false));

    shadow.appendChild(editor);
  }

  _cameraSelectField() {
    const field = document.createElement("div");
    field.className = "field";

    const lbl = document.createElement("label");
    lbl.textContent = "Camera";

    const select = document.createElement("select");
    const cameras = this._cameras ?? [];

    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = this._cameras === null
      ? "Loading cameras…"
      : cameras.length ? "— select a camera —" : "No cameras configured";
    placeholder.disabled = true;
    select.appendChild(placeholder);

    for (const { name } of cameras) {
      const opt = document.createElement("option");
      opt.value = name;
      opt.textContent = name;
      select.appendChild(opt);
    }

    select.value = this._config.camera_name ?? "";
    if (!select.value) select.value = "";

    select.addEventListener("change", () => {
      if (select.value) this._fire({ ...this._config, camera_name: select.value });
    });

    field.appendChild(lbl);
    field.appendChild(select);
    return field;
  }

  _textField(key, label, value, placeholder) {
    const field = document.createElement("div");
    field.className = "field";

    const lbl = document.createElement("label");
    lbl.textContent = label;

    const input = document.createElement("input");
    input.type = "text";
    input.value = value;
    input.placeholder = placeholder;
    input.addEventListener("change", () => {
      this._fire({ ...this._config, [key]: input.value });
    });

    field.appendChild(lbl);
    field.appendChild(input);
    return field;
  }

  _numberField(key, label, value, min, max) {
    const field = document.createElement("div");
    field.className = "field";

    const lbl = document.createElement("label");
    lbl.textContent = label;

    const input = document.createElement("input");
    input.type = "number";
    input.value = value;
    input.min = min;
    input.max = max;
    input.addEventListener("change", () => {
      const v = Math.min(max, Math.max(min, parseInt(input.value, 10) || min));
      input.value = v;
      this._fire({ ...this._config, [key]: v });
    });

    const hint = document.createElement("div");
    hint.className = "hint";
    hint.textContent = `Value between ${min} and ${max}`;

    field.appendChild(lbl);
    field.appendChild(input);
    field.appendChild(hint);
    return field;
  }

  _toggleField(key, label, checked) {
    const field = document.createElement("div");
    field.className = "field";

    const row = document.createElement("div");
    row.className = "toggle-row";

    const lbl = document.createElement("span");
    lbl.className = "toggle-label";
    lbl.textContent = label;

    const toggle = document.createElement("label");
    toggle.className = "toggle";

    const input = document.createElement("input");
    input.type = "checkbox";
    input.checked = checked;
    input.addEventListener("change", () => {
      this._fire({ ...this._config, [key]: input.checked });
    });

    const track = document.createElement("span");
    track.className = "slider-track";

    toggle.appendChild(input);
    toggle.appendChild(track);
    row.appendChild(lbl);
    row.appendChild(toggle);
    field.appendChild(row);
    return field;
  }
}


try {
  customElements.define("pan-tilt-camera-card", PanTiltCameraCard);
  customElements.define("pan-tilt-camera-card-editor", PanTiltCameraCardEditor);
  console.info(
    "%c pan-tilt-camera-card %c loaded",
    "background:#03a9f4;color:#fff;padding:2px 6px;border-radius:4px 0 0 4px;font-weight:bold",
    "background:#e8e8e8;color:#333;padding:2px 6px;border-radius:0 4px 4px 0",
  );
} catch (e) {
  console.error("[pan-tilt-camera-card] Failed to register custom elements:", e);
}

window.customCards = window.customCards || [];
window.customCards.push({
  type: "pan-tilt-camera-card",
  name: "PTZ Camera Card",
  description: "Control a PTZ camera with directional buttons",
});
