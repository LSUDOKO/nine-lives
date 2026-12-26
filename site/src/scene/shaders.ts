const NOISE = /* glsl */ `
  float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
  float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3. - 2. * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
  }
  vec3 dither(vec3 c) { return c + (hash(gl_FragCoord.xy) - .5) / 160.; }
`;

/** The studio around the glass: a bone softbox above, an ember strip left, a bone strip right. */
const STUDIO = /* glsl */ `
  float strip(float a, float at, float w) { float d = (a - at) / w; return exp(-d * d); }
  vec3 studio(vec3 d, float top) {
    float a = atan(d.x, d.z);
    float mid = smoothstep(-.55, .05, d.y) * smoothstep(.98, .5, d.y);
    vec3 c = mix(vec3(.012, .006, .005), vec3(.085, .036, .026), smoothstep(-.5, 1., d.y));
    c += vec3(1., .93, .84) * smoothstep(.72, .93, d.y) * top;
    c += vec3(1., .22, .09) * strip(a, -1.25, .3) * mid * 1.1;
    c += vec3(1., .9, .78) * strip(a, 1.05, .1) * mid * 2.2;
    c += vec3(1., .55, .2) * strip(a, 2.5, .34) * mid * .8;
    return c;
  }
`;

export const glass = {
  vertex: /* glsl */ `
    attribute vec4 aLight;
    varying vec3 vN, vP, vLocal;
    varying vec4 vLight;
    void main() {
      vec4 world = modelMatrix * instanceMatrix * vec4(position, 1.);
      vP = world.xyz;
      vLocal = position;
      vLight = aLight;
      vN = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * normal);
      gl_Position = projectionMatrix * viewMatrix * world;
    }
  `,
  fragment: /* glsl */ `
    uniform sampler2D uBehind;
    uniform vec2 uScreen;
    uniform float uBend, uLampY, uFade, uShine;
    varying vec3 vN, vP, vLocal;
    varying vec4 vLight;
    ${NOISE}
    ${STUDIO}
    void main() {
      vec3 V = normalize(vP - cameraPosition);
      vec3 N = normalize(vN) * (gl_FrontFacing ? 1. : -1.);
      float facing = clamp(dot(-V, N), 0., 1.);
      float rim = pow(1. - facing, 2.6);
      vec3 nView = mat3(viewMatrix) * N;
      vec2 uv = gl_FragCoord.xy / uScreen;
      vec2 push = -nView.xy * (.25 + rim) * uBend;
      vec3 behind = vec3(
        texture2D(uBehind, uv + push * .9).r,
        texture2D(uBehind, uv + push).g,
        texture2D(uBehind, uv + push * 1.12).b
      );
      vec3 mirror = studio(reflect(V, N), 1.);
      vec3 through = studio(refract(V, N, .72), .15);
      vec3 lampAt = vLocal - vec3(0., uLampY, 0.);
      float near = 1. / (.5 + dot(lampAt, lampAt) * 9.);
      vec3 c = behind * (.97 - rim * .8);
      c += through * rim * .2;
      c += vec3(1., .86, .74) * pow(1. - facing, 7.) * (.3 + .5 * smoothstep(-.4, .9, N.y));
      c += mirror * uShine * (.03 + rim * .9);
      c += vLight.rgb * vLight.a * near * (.1 + rim * 1.1);
      gl_FragColor = vec4((1. - exp(-c * 1.25)) * uFade, 1.);
      #include <colorspace_fragment>
      gl_FragColor.rgb = dither(gl_FragColor.rgb);
    }
  `,
  /** The far wall of each vessel. It only adds light, so it needs no sorting. */
  back: /* glsl */ `
    uniform float uLampY, uFade, uShine;
    varying vec3 vN, vP, vLocal;
    varying vec4 vLight;
    ${STUDIO}
    void main() {
      vec3 V = normalize(vP - cameraPosition);
      vec3 N = normalize(vN) * (gl_FrontFacing ? 1. : -1.);
      float rim = pow(1. - clamp(dot(-V, N), 0., 1.), 2.2);
      vec3 lampAt = vLocal - vec3(0., uLampY, 0.);
      float near = 1. / (.5 + dot(lampAt, lampAt) * 9.);
      vec3 c = studio(reflect(V, N), .06) * uShine * (.02 + rim * .55) + vLight.rgb * vLight.a * near * (.06 + rim * .6);
      gl_FragColor = vec4(c * uFade, 1.);
      #include <colorspace_fragment>
      gl_FragColor.rgb *= .55;
    }
  `,
};

export const cells = {
  vertex: /* glsl */ `
    attribute vec3 aCell;
    attribute float aSeed;
    uniform float uClock, uLost;
    varying float vOn, vShade, vLost;
    void main() {
      float beat = sin(uClock * 1.6 - length(aCell) * 1.15 + aSeed * 1.4);
      float page = step(.6, fract(aSeed * 7.31 + floor(uClock * .9 + aSeed * 5.) * .381));
      vOn = page * (.35 + .65 * smoothstep(-.2, 1., beat));
      vLost = smoothstep(aSeed * .55, aSeed * .55 + .45, uLost);
      vec3 p = position * (.72 + vOn * .4) * (1. - vLost) + aCell * .2;
      p.y -= vLost * vLost * (1.1 + aSeed * 1.2);
      p.xz += aCell.xz * vLost * vLost * .16;
      vec3 n = normalize(mat3(modelMatrix) * normal);
      vShade = .5 + .5 * n.y + .22 * n.x;
      gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(p, 1.);
    }
  `,
  fragment: /* glsl */ `
    uniform float uFade;
    varying float vOn, vShade, vLost;
    void main() {
      vec3 cold = vec3(.052, .02, .014) * (.35 + vShade);
      vec3 hot = mix(vec3(.75, .07, .015), vec3(1., .42, .11), vOn * vOn);
      vec3 c = mix(cold, hot * (.35 + vShade * .65), smoothstep(0., .6, vOn) * (1. - vLost));
      gl_FragColor = vec4(c * uFade * (1. - vLost * .92), 1.);
      #include <colorspace_fragment>
    }
  `,
};

/** A thread of light between two points, with traffic that moves at the machine's clock. */
export const thread = {
  vertex: /* glsl */ `
    uniform vec3 uA, uB, uMid;
    uniform float uWidth;
    varying float vT;
    void main() {
      float t = position.y + .5;
      vT = t;
      vec3 p = mix(mix(uA, uMid, t), mix(uMid, uB, t), t);
      vec3 dir = normalize(mix(uMid - uA, uB - uMid, t));
      vec3 side = normalize(cross(dir, vec3(0., 1., .001)));
      p += (side * position.x + cross(side, dir) * position.z) * uWidth;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
    }
  `,
  fragment: /* glsl */ `
    uniform vec3 uColor;
    uniform float uClock, uLevel, uBeats, uSolid, uFade;
    varying float vT;
    void main() {
      float beat = pow(.5 + .5 * sin((vT * uBeats - uClock * .55) * 6.2832), 14.);
      float ends = smoothstep(0., .08, vT) * smoothstep(1., .92, vT);
      gl_FragColor = vec4(uColor * (uSolid + beat * 1.5) * uLevel * mix(1., ends, uFade), 1.);
      #include <colorspace_fragment>
    }
  `,
};

export const glow = {
  vertex: /* glsl */ `
    attribute vec4 aAt;
    attribute vec3 aColor;
    varying vec2 vUv;
    varying vec3 vColor;
    void main() {
      vUv = position.xy * 2.;
      vColor = aColor;
      vec4 v = modelViewMatrix * vec4(aAt.xyz, 1.);
      v.xy += position.xy * aAt.w;
      gl_Position = projectionMatrix * v;
    }
  `,
  fragment: /* glsl */ `
    varying vec2 vUv;
    varying vec3 vColor;
    ${NOISE}
    void main() {
      float d = length(vUv);
      float halo = pow(max(0., 1. - d), 3.4) * .3 + exp(-d * d * 120.) * .9;
      vec3 c = vColor * halo;
      gl_FragColor = vec4(c, 1.);
      #include <colorspace_fragment>
      gl_FragColor.rgb = max(vec3(0.), gl_FragColor.rgb + (hash(gl_FragCoord.xy) - .5) / 90. * smoothstep(0., .01, halo));
    }
  `,
};

export const floor = {
  vertex: /* glsl */ `
    varying vec3 vP;
    void main() {
      vP = (modelMatrix * vec4(position, 1.)).xyz;
      gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.);
    }
  `,
  fragment: /* glsl */ `
    uniform vec3 uInk;
    uniform vec4 uPools[3];
    uniform vec3 uTints[3];
    varying vec3 vP;
    ${NOISE}
    void main() {
      vec3 c = vec3(0.);
      for (int i = 0; i < 3; i++) {
        vec2 d = vP.xz - uPools[i].xy;
        c += uTints[i] * uPools[i].w / (1. + dot(d, d) * uPools[i].z);
      }
      float edge = smoothstep(9., 3., length(vP.xz));
      c *= edge * (.82 + .18 * noise(vP.xz * vec2(3., 26.)));
      vec3 V = normalize(cameraPosition - vP);
      float show = mix(.1, .5, pow(1. - clamp(V.y, 0., 1.), 3.)) * edge;
      gl_FragColor = vec4(uInk + c, 1. - show);
      #include <colorspace_fragment>
      gl_FragColor.rgb = dither(gl_FragColor.rgb);
    }
  `,
};

export const smoke = {
  vertex: /* glsl */ `
    uniform vec3 uAt;
    varying vec2 vUv;
    void main() {
      vUv = uv;
      vec4 v = modelViewMatrix * vec4(uAt, 1.);
      v.xy += position.xy * vec2(.9, 1.9);
      gl_Position = projectionMatrix * v;
    }
  `,
  fragment: /* glsl */ `
    uniform float uTime, uLevel;
    varying vec2 vUv;
    ${NOISE}
    void main() {
      float rise = vUv.y;
      float sway = (noise(vec2(rise * 2.6 - uTime * .34, 3.)) - .5) * .62 * rise;
      float wide = .018 + rise * .085;
      float x = vUv.x - .5 - sway;
      float curl = exp(-x * x / (wide * wide)) * (.55 + .45 * noise(vec2(x * 26., rise * 9. - uTime * .8)));
      float a = curl * smoothstep(0., .1, rise) * smoothstep(1., .35, rise) * uLevel * .3;
      gl_FragColor = vec4(vec3(.93, .84, .76) * a, a);
      #include <colorspace_fragment>
    }
  `,
};

/** The page's own headline, drawn where the HTML one stands, so the glass can bend it. */
export const title = {
  vertex: /* glsl */ `
    uniform vec4 uRect;
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = vec4(uRect.xy + uv * uRect.zw, .999, 1.);
    }
  `,
  fragment: /* glsl */ `
    uniform sampler2D uText;
    varying vec2 vUv;
    void main() {
      gl_FragColor = texture2D(uText, vUv);
      if (gl_FragColor.a < .004) discard;
      #include <colorspace_fragment>
    }
  `,
};
