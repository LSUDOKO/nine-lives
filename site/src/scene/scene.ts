import {
  AdditiveBlending,
  BoxGeometry,
  CanvasTexture,
  Color,
  CylinderGeometry,
  Curve,
  DataTexture,
  FrontSide,
  BackSide,
  Group,
  HalfFloatType,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  InstancedMesh,
  LatheGeometry,
  Mesh,
  NormalBlending,
  Object3D,
  PerspectiveCamera,
  PlaneGeometry,
  Scene,
  ShaderMaterial,
  SplineCurve,
  TubeGeometry,
  SRGBColorSpace,
  Vector2,
  Vector3,
  Vector4,
  WebGLRenderer,
  WebGLRenderTarget,
  type BufferGeometry,
} from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { Resolution } from "./adapt.ts";
import { LIVES, pose } from "./sequence.ts";
import * as shader from "./shaders.ts";

export type View = {
  /** Position in the kill, 0 to 6. */
  k: number;
  /** How much of the machine is lost, as on stock virtax. */
  lost: number;
  /** Camera shot: 0 hero, 1 stock, 2 walk. */
  shot: number;
};

type Shot = { at: [number, number, number]; look: [number, number, number]; fov: number };

const WIDE: Shot[] = [
  { at: [0.7, 2.75, 11], look: [-1.35, 1.5, 0], fov: 33 },
  { at: [-1.1, 2.5, 10.4], look: [1.95, 2.0, 0], fov: 33 },
  { at: [1.4, 2.7, 9.9], look: [-1.75, 1.95, 0], fov: 33 },
];
const TALL: Shot[] = [
  { at: [0.3, 3.3, 13.6], look: [0, 0.72, 0], fov: 40 },
  { at: [-1.4, 3.2, 12], look: [0, 2.75, 0], fov: 40 },
  { at: [1, 3.4, 11.6], look: [0, 2.6, 0], fov: 40 },
];
/** Where the burning lamp stands, as an angle from the front of the ring. */
const FRONT = { wide: 0.6, tall: 0.24 };

const RING = 2.85;
const CORE_Y = 1.36;
const LAMP = 0.98;
const FILAMENT_Y = 0.74;
const INK = new Color("#130b09");
const EMBER = new Color("#ff5a36");
const AMBER = new Color("#ffb454");
const BONE = new Color("#f5ebdd");

function lampGeometry(detail: number): BufferGeometry {
  const outline = [
    [0.001, 0], [0.27, 0], [0.33, 0.03], [0.34, 0.075], [0.3, 0.115], [0.25, 0.14], [0.275, 0.165], [0.28, 0.2], [0.245, 0.235],
    [0.225, 0.265], [0.26, 0.34], [0.325, 0.5], [0.365, 0.72], [0.365, 0.96], [0.325, 1.17], [0.235, 1.34], [0.12, 1.43], [0.001, 1.46],
  ].map(([x, y]) => new Vector2(x, y));
  return new LatheGeometry(new SplineCurve(outline).getPoints(Math.round(detail * 1.4)), detail);
}

/** A lamp's filament: three tall loops on one stem. */
class Loops extends Curve<Vector3> {
  override getPoint(t: number, out = new Vector3()) {
    const loop = Math.min(2, Math.floor(t * 3));
    const a = (t * 3 - loop) * Math.PI;
    const wide = Math.sin(a) ** 0.8 * Math.sin(2 * a) * 0.1;
    const turn = (loop * Math.PI) / 3;
    return out.set(Math.cos(turn) * wide, Math.sin(a) * 0.62 - 0.36, Math.sin(turn) * wide);
  }
}

export class LifeScene {
  readonly view: View = { k: 0, lost: 0, shot: 0 };
  /** Which of the nine lamps holds the running monitor. */
  active = 0;
  readonly gpu: string;

  private renderer: WebGLRenderer;
  private scene = new Scene();
  private camera = new PerspectiveCamera(33, 1, 0.1, 60);
  private behind = new WebGLRenderTarget(4, 4, { type: HalfFloatType, samples: 4 });
  private blank = new DataTexture(new Uint8Array([4, 2, 2, 255]), 1, 1);
  private clock = 0;
  private time = 0;
  private spin = 0;
  private pointer = new Vector2();
  private lean = new Vector2();
  private last = 0;
  private running = false;
  private resolution: Resolution;
  private size = new Vector2();

  private lampLight = new InstancedBufferAttribute(new Float32Array(LIVES * 4), 4);
  private lampSets: InstancedMesh[] = [];
  private filaments: InstancedMesh;
  private filamentHeat = new InstancedBufferAttribute(new Float32Array(LIVES), 1);
  private cores: Object3D[] = [];
  private mirror = new Group();
  private glows: InstancedBufferGeometry;
  private glowAt = new InstancedBufferAttribute(new Float32Array(16 * 4), 4);
  private glowColor = new InstancedBufferAttribute(new Float32Array(16 * 3), 3);
  private u = {
    uBehind: { value: this.behind.texture },
    uScreen: { value: new Vector2(1, 1) },
    uClock: { value: 0 },
    uTime: { value: 0 },
    uLost: { value: 0 },
  };
  private pools = [new Vector4(), new Vector4(), new Vector4()];
  private tints = [new Color(), new Color(), new Color()];
  private link: ShaderMaterial;
  private nextLink: ShaderMaterial;
  private beam: ShaderMaterial;
  private client: ShaderMaterial;
  private smoke: ShaderMaterial;
  private heading: { mesh: Mesh; material: ShaderMaterial; element: HTMLElement } | null = null;

  constructor(private canvas: HTMLCanvasElement) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    const gl = this.renderer.getContext();
    const info = gl.getExtension("WEBGL_debug_renderer_info");
    this.gpu = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
    this.renderer.setClearColor(INK, 1);
    this.renderer.info.autoReset = false;
    const small = Math.min(innerWidth, innerHeight) < 700;
    this.resolution = new Resolution(Math.min(devicePixelRatio, small ? 1.75 : 1.5));

    const world = new Group();
    this.mirror.scale.y = -1;
    this.scene.add(world, this.mirror);

    const lampShape = lampGeometry(small ? 32 : 44);
    lampShape.setAttribute("aLight", this.lampLight);
    const coreShape = new RoundedBoxGeometry(1.62, 1.62, 1.62, 5, 0.32);
    coreShape.setAttribute("aLight", new InstancedBufferAttribute(new Float32Array(4), 4));

    const glassMaterial = (side: typeof FrontSide | typeof BackSide, lampY: number, bend: number, fade: number, shine = 1) =>
      new ShaderMaterial({
        vertexShader: shader.glass.vertex,
        fragmentShader: side === FrontSide ? shader.glass.fragment : shader.glass.back,
        uniforms: { ...this.u, uBehind: fade < 1 ? { value: this.blank } : this.u.uBehind, uBend: { value: bend }, uLampY: { value: lampY }, uFade: { value: fade }, uShine: { value: shine } },
        side,
        depthWrite: side === FrontSide,
        blending: side === FrontSide ? NormalBlending : AdditiveBlending,
        transparent: true,
      });

    const place = (parent: Object3D, mesh: Object3D, order: number, layer: number) => {
      mesh.renderOrder = order;
      mesh.frustumCulled = false;
      mesh.layers.set(layer);
      parent.add(mesh);
    };

    /* Mirror image under the floor (cheap: only the front walls), then the floor over it. */
    for (const [parent, fade, layer, base] of [[this.mirror, 0.8, 0, 0], [world, 1, 1, 40]] as const) {
      const lamps = new InstancedMesh(lampShape, glassMaterial(FrontSide, FILAMENT_Y, 0.075, fade), LIVES);
      this.lampSets.push(lamps);
      if (parent === world) {
        const backs = new InstancedMesh(lampShape, glassMaterial(BackSide, FILAMENT_Y, 0, fade), LIVES);
        this.lampSets.push(backs);
        place(parent, backs, base + 1, 0);
      }
      place(parent, lamps, base + 6, parent === world ? layer : 0);

      const core = new Group();
      this.cores.push(core);
      parent.add(core);
      const lattice = new Mesh(this.latticeGeometry(), new ShaderMaterial({
        vertexShader: shader.cells.vertex,
        fragmentShader: shader.cells.fragment,
        uniforms: { ...this.u, uFade: { value: fade } },
      }));
      place(core, lattice, base, 0);
      if (parent === world) {
        const shell = new InstancedMesh(coreShape, glassMaterial(FrontSide, 0, 0.06, fade, 0.3), 1);
        shell.setMatrixAt(0, new Object3D().matrix);
        place(core, shell, base + 5, 1);
        const shellBack = new InstancedMesh(coreShape, glassMaterial(BackSide, 0, 0, fade, 0.3), 1);
        shellBack.setMatrixAt(0, new Object3D().matrix);
        place(core, shellBack, base + 1, 0);
      }
    }

    const ground = new Mesh(new PlaneGeometry(24, 24), new ShaderMaterial({
      vertexShader: shader.floor.vertex,
      fragmentShader: shader.floor.fragment,
      uniforms: { uInk: { value: INK }, uPools: { value: this.pools }, uTints: { value: this.tints } },
      transparent: true,
      depthWrite: false,
    }));
    ground.rotation.x = -Math.PI / 2;
    place(world, ground, 20, 0);

    const wire = new TubeGeometry(new Loops(), 132, 0.0095, 5);
    wire.setAttribute("aHeat", this.filamentHeat);
    this.filaments = new InstancedMesh(wire, new ShaderMaterial({
      vertexShader: `attribute float aHeat; varying float vHeat; void main() { vHeat = aHeat; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }`,
      fragmentShader: `varying float vHeat; void main() { gl_FragColor = vec4(mix(vec3(.1, .045, .03), vec3(1., .36, .14), vHeat) + vHeat * vHeat * vec3(.2, .3, .25), 1.);
#include <colorspace_fragment>
}`,
    }), LIVES);
    place(world, this.filaments, 32, 0);

    const line = new CylinderGeometry(1, 1, 1, 5, 48, true);
    const makeThread = (color: Color, width: number, beats: number, solid: number, fadeEnds: number) => {
      const material = new ShaderMaterial({
        vertexShader: shader.thread.vertex,
        fragmentShader: shader.thread.fragment,
        uniforms: {
          uA: { value: new Vector3() }, uB: { value: new Vector3() }, uMid: { value: new Vector3() },
          uWidth: { value: width }, uColor: { value: color }, uClock: this.u.uClock, uLevel: { value: 1 },
          uBeats: { value: beats }, uSolid: { value: solid }, uFade: { value: fadeEnds },
        },
        transparent: true, depthWrite: false, blending: AdditiveBlending,
      });
      place(world, new Mesh(line, material), 31, 0);
      return material;
    };
    this.client = makeThread(BONE.clone(), 0.013, 9, 0.3, 1);
    this.client.uniforms.uA!.value.set(-13, CORE_Y + 0.1, -1.2);
    this.client.uniforms.uMid!.value.set(0, CORE_Y - 0.1, 0.25);
    this.client.uniforms.uB!.value.set(13, CORE_Y + 0.1, -1.2);
    this.link = makeThread(EMBER.clone(), 0.012, 3, 0.55, 0);
    this.nextLink = makeThread(EMBER.clone(), 0.012, 3, 0.55, 0);
    this.beam = makeThread(AMBER.clone(), 0.02, 5, 0.8, 0);

    this.glows = new InstancedBufferGeometry();
    const quad = new PlaneGeometry(1, 1);
    this.glows.index = quad.index;
    this.glows.setAttribute("position", quad.getAttribute("position"));
    this.glows.setAttribute("aAt", this.glowAt);
    this.glows.setAttribute("aColor", this.glowColor);
    const glowMesh = new Mesh(this.glows, new ShaderMaterial({
      vertexShader: shader.glow.vertex, fragmentShader: shader.glow.fragment,
      transparent: true, depthWrite: false, depthTest: false, blending: AdditiveBlending,
    }));
    place(world, glowMesh, 60, 1);

    this.smoke = new ShaderMaterial({
      vertexShader: shader.smoke.vertex, fragmentShader: shader.smoke.fragment,
      uniforms: { uAt: { value: new Vector3() }, uTime: this.u.uTime, uLevel: { value: 0 } },
      transparent: true, depthWrite: false, blending: AdditiveBlending,
    });
    place(world, new Mesh(new PlaneGeometry(1, 1), this.smoke), 61, 1);

    if (matchMedia("(hover: hover)").matches) {
      window.addEventListener("pointermove", (e) => this.pointer.set(e.clientX / innerWidth - 0.5, e.clientY / innerHeight - 0.5), { passive: true });
    }
  }

  private latticeGeometry(): InstancedBufferGeometry {
    const box = new BoxGeometry(0.135, 0.135, 0.135);
    const geometry = new InstancedBufferGeometry();
    geometry.index = box.index;
    geometry.setAttribute("position", box.getAttribute("position"));
    geometry.setAttribute("normal", box.getAttribute("normal"));
    const cell: number[] = [];
    const seed: number[] = [];
    let s = 9;
    for (let x = -3; x <= 3; x++)
      for (let y = -3; y <= 3; y++)
        for (let z = -3; z <= 3; z++) {
          if (Math.max(Math.abs(x), Math.abs(y), Math.abs(z)) < 3) continue;
          cell.push(x, y, z);
          s = (s * 16807) % 2147483647;
          seed.push(s / 2147483647);
        }
    geometry.setAttribute("aCell", new InstancedBufferAttribute(new Float32Array(cell), 3));
    geometry.setAttribute("aSeed", new InstancedBufferAttribute(new Float32Array(seed), 1));
    geometry.instanceCount = seed.length;
    return geometry;
  }

  /** Draws `element`'s own text inside the scene, behind the glass. False when the browser cannot set it alike. */
  bendHeading(element: HTMLElement): boolean {
    if (!("letterSpacing" in CanvasRenderingContext2D.prototype)) return false;
    const material = new ShaderMaterial({
      vertexShader: shader.title.vertex, fragmentShader: shader.title.fragment,
      uniforms: { uRect: { value: new Vector4() }, uText: { value: null } },
      transparent: true, depthTest: false, depthWrite: false,
    });
    const mesh = new Mesh(new PlaneGeometry(1, 1), material);
    mesh.frustumCulled = false;
    mesh.renderOrder = 30;
    this.scene.add(mesh);
    this.heading = { mesh, material, element };
    return true;
  }

  private paintHeading() {
    if (!this.heading) return;
    const { element, material } = this.heading;
    const box = element.getBoundingClientRect();
    const style = getComputedStyle(element);
    const size = Number.parseFloat(style.fontSize);
    const scale = Math.min(2, Math.max(1, devicePixelRatio));
    const pad = size * 0.2;
    const sheet = document.createElement("canvas");
    sheet.width = Math.ceil((box.width + pad * 2) * scale);
    sheet.height = Math.ceil((box.height + pad * 2) * scale);
    const c = sheet.getContext("2d")!;
    c.scale(scale, scale);
    c.font = `${style.fontWeight} ${size}px ${style.fontFamily}`;
    c.letterSpacing = style.letterSpacing;
    c.textBaseline = "alphabetic";
    const lines = [...element.querySelectorAll<HTMLElement>("[data-line]")];
    for (const line of lines) {
      const at = line.getBoundingClientRect();
      const top = at.top - box.top + pad;
      const m = c.measureText("H");
      const base = top + (at.height + m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2;
      const chrome = c.createLinearGradient(0, base - size * 0.74, 0, base + size * 0.2);
      for (const [stop, color] of [[0, "#fffaf2"], [0.36, "#f5ebdd"], [0.57, "#c2ab9a"], [0.64, "#8d7364"], [0.72, "#f0dcc6"], [0.9, "#fffaf2"]] as const) chrome.addColorStop(stop, color);
      c.fillStyle = chrome;
      c.fillText(line.textContent ?? "", at.left - box.left + pad, base);
    }
    material.uniforms.uText!.value?.dispose();
    const texture = new CanvasTexture(sheet);
    texture.colorSpace = SRGBColorSpace;
    texture.anisotropy = 4;
    material.uniforms.uText!.value = texture;
    this.heading.mesh.userData = { pad, width: box.width, height: box.height };
  }

  private resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.size.set(w, h);
    this.renderer.setPixelRatio(this.resolution.ratio);
    this.renderer.setSize(w, h, false);
    this.behind.setSize(Math.ceil(w * this.resolution.ratio * 0.75), Math.ceil(h * this.resolution.ratio * 0.75));
    this.u.uScreen.value.set(this.canvas.width, this.canvas.height);
    this.paintHeading();
    if (!this.running) this.render(0);
  }

  private get tall() {
    return this.size.x / this.size.y < 0.9;
  }

  private aim(dt: number) {
    const shots = this.tall ? TALL : WIDE;
    const i = Math.min(shots.length - 2, Math.floor(this.view.shot));
    const t = this.view.shot - i;
    const a = shots[i]!;
    const b = shots[i + 1]!;
    const mix = (n: 0 | 1 | 2, key: "at" | "look") => a[key][n] + (b[key][n] - a[key][n]) * t;
    const wide = this.tall ? 1 : Math.max(1, 1.5 / (this.size.x / this.size.y));
    this.lean.lerp(this.pointer, 1 - Math.exp(-dt * 3));
    this.camera.fov = a.fov + (b.fov - a.fov) * t;
    this.camera.aspect = this.size.x / this.size.y;
    this.camera.position.set(mix(0, "at") * wide + this.lean.x * 0.9, mix(1, "at") - this.lean.y * 0.5, mix(2, "at") * wide);
    this.camera.lookAt(mix(0, "look"), mix(1, "look"), 0);
    this.camera.updateProjectionMatrix();
  }

  private lampAngle(i: number) {
    return ((this.spin - i) / LIVES) * Math.PI * 2 + (this.tall ? FRONT.tall : FRONT.wide);
  }

  private spot(i: number, y: number, out = new Vector3()) {
    const a = this.lampAngle(i);
    return out.set(Math.sin(a) * RING, y * LAMP, Math.cos(a) * RING);
  }

  /** True when a point of the page lies on the lamp that burns. */
  isOnActiveLamp(x: number, y: number) {
    const box = this.canvas.getBoundingClientRect();
    const low = this.spot(this.active, 0).project(this.camera);
    const high = this.spot(this.active, 1.46).project(this.camera);
    const toX = (n: number) => box.left + ((n + 1) / 2) * box.width;
    const toY = (n: number) => box.top + ((1 - n) / 2) * box.height;
    const tall = toY(low.y) - toY(high.y);
    return Math.abs(x - toX(high.x)) < tall * 0.3 && y > toY(high.y) - 8 && y < toY(low.y) + 8;
  }

  render(dt: number) {
    const p = pose(this.view.k);
    const alive = 1 - this.view.lost;
    this.time += dt;
    this.clock += dt * p.clock * (this.view.lost > 0 ? 0 : 1);
    this.u.uClock.value = this.clock;
    this.u.uTime.value = this.time;
    this.u.uLost.value = this.view.lost;
    const target = this.active + p.turn;
    this.spin = target;
    this.aim(dt);

    const old = p.old * Math.min(1, alive * 8 - 7 < 0 ? 0 : alive * 8 - 7);
    const light = (i: number) => (i === this.active ? old : i === (this.active + 1) % LIVES ? p.next : 0);
    const flicker = 0.94 + 0.06 * Math.sin(this.time * 9.1) * Math.sin(this.time * 5.3);

    /* Lamps are drawn far to near, because each one bends what stands behind it. */
    const order = Array.from({ length: LIVES }, (_, i) => i).sort((a, b) => Math.cos(this.lampAngle(a)) - Math.cos(this.lampAngle(b)));
    const dummy = new Object3D();
    order.forEach((i, slot) => {
      this.spot(i, 0, dummy.position);
      dummy.rotation.y = this.lampAngle(i);
      dummy.scale.setScalar(LAMP);
      dummy.updateMatrix();
      for (const set of this.lampSets) set.setMatrixAt(slot, dummy.matrix);
      const l = light(i) * flicker;
      this.lampLight.setXYZW(slot, EMBER.r, EMBER.g, EMBER.b, l * 1.75);
      this.spot(i, FILAMENT_Y, dummy.position);
      dummy.rotation.y = this.lampAngle(i) + 0.6;
      dummy.updateMatrix();
      this.filaments.setMatrixAt(slot, dummy.matrix);
      this.filamentHeat.setX(slot, l);
    });
    for (const set of this.lampSets) set.instanceMatrix.needsUpdate = true;
    this.lampLight.needsUpdate = true;
    this.filaments.instanceMatrix.needsUpdate = true;
    this.filamentHeat.needsUpdate = true;

    const core = new Vector3(0, CORE_Y + Math.sin(this.clock * 0.7) * 0.035, 0);
    for (const c of this.cores) {
      c.position.copy(core);
      c.rotation.set(0.1, 0.62 + this.clock * 0.11, 0);
    }

    const next = this.active + 1;
    const from = this.spot(this.active, FILAMENT_Y);
    const to = this.spot(next, FILAMENT_Y);
    const thread = (m: ShaderMaterial, a: Vector3, level: number, lift: number) => {
      const end = core.clone().add(a.clone().setY(0).normalize().multiplyScalar(0.86));
      m.uniforms.uA!.value.copy(a);
      m.uniforms.uB!.value.copy(end);
      m.uniforms.uMid!.value.copy(a).lerp(end, 0.5).setY(Math.max(a.y, end.y) + lift);
      m.uniforms.uLevel!.value = level;
    };
    thread(this.link, from, old, 0.12);
    thread(this.nextLink, to, p.next, 0.12);

    const home = this.spot(this.active, 0.4);
    const nextHome = this.spot(next, 0.4);
    const keeper = home.lerp(nextHome, p.keeperAt);
    keeper.y += Math.sin(p.keeperAt * Math.PI) * 1.5;
    thread(this.beam, keeper, p.read * alive, 0.5);

    const glows: [Vector3, number, Color, number][] = [
      [from, 2.9, EMBER, old * flicker],
      [to, 2.9, EMBER, p.next * flicker],
      [keeper, 0.55 + p.keeperGlow * 0.75, AMBER, p.keeperGlow * alive],
      [core, 4.4, EMBER, (0.12 + 0.16 * p.clock) * alive],
    ];
    glows.forEach(([at, size, color, level], i) => {
      this.glowAt.setXYZW(i, at.x, at.y, at.z, size);
      this.glowColor.setXYZ(i, color.r * level, color.g * level, color.b * level);
    });
    this.glows.instanceCount = glows.length;
    this.glowAt.needsUpdate = true;
    this.glowColor.needsUpdate = true;

    this.pools[0]!.set(from.x, from.z, 1.5, old * 0.19);
    this.pools[1]!.set(to.x, to.z, 1.5, p.next * 0.19);
    this.pools[2]!.set(0, 0, 0.55, (0.06 + 0.05 * p.clock) * alive);
    this.tints[0]!.copy(EMBER);
    this.tints[1]!.copy(EMBER);
    this.tints[2]!.copy(EMBER).lerp(AMBER, 0.35);

    this.client.uniforms.uLevel!.value = 0.12 + 0.75 * alive;
    this.smoke.uniforms.uAt!.value.copy(this.spot(this.active, 2.35));
    this.smoke.uniforms.uLevel!.value = Math.max(p.smoke, this.view.lost > 0.02 ? 1 - this.view.lost * 0.6 : 0);

    if (this.heading) {
      const box = this.heading.element.getBoundingClientRect();
      const frame = this.canvas.getBoundingClientRect();
      const { pad, width, height } = this.heading.mesh.userData as { pad: number; width: number; height: number };
      const x = box.left - frame.left - pad;
      const y = box.top - frame.top - pad;
      const w = width + pad * 2;
      const h = height + pad * 2;
      this.heading.mesh.visible = y + h > 0;
      this.heading.material.uniforms.uRect!.value.set((x / this.size.x) * 2 - 1, 1 - ((y + h) / this.size.y) * 2, (w / this.size.x) * 2, (h / this.size.y) * 2);
    }

    this.camera.layers.set(0);
    this.renderer.setRenderTarget(this.behind);
    this.renderer.render(this.scene, this.camera);
    this.renderer.setRenderTarget(null);
    this.camera.layers.enable(1);
    this.renderer.render(this.scene, this.camera);
  }

  /** Compiles the shaders off the main thread, once for each of the two places that are drawn to. */
  async prepare() {
    this.size.set(this.canvas.clientWidth, this.canvas.clientHeight);
    this.camera.layers.enable(1);
    this.renderer.setRenderTarget(this.behind);
    const first = this.renderer.compileAsync(this.scene, this.camera);
    this.renderer.setRenderTarget(null);
    await Promise.all([first, this.renderer.compileAsync(this.scene, this.camera)]);
    this.resize();
    new ResizeObserver(() => this.resize()).observe(this.canvas);
  }

  start() {
    if (this.running) return;
    this.running = true;
    this.last = performance.now();
    this.resolution.restart();
    this.renderer.setAnimationLoop((now) => {
      const dt = Math.min(0.1, Math.max(0, (now - this.last) / 1000));
      this.last = now;
      if (this.resolution.frame(dt * 1000)) this.resize();
      this.render(Math.min(dt, 0.05));
    });
  }

  stop() {
    this.running = false;
    this.renderer.setAnimationLoop(null);
  }
}
