import { useEffect, useRef } from "react";
import * as THREE from "three";
import { FLAGSHIP_TRANSFER_CALIBRATION_PROBS, computeScaledTransferProbs } from "../lib/scientificHelpers";

export type ShowcaseStageId = "prism" | "probabilities" | "calibration" | "conformal" | "decisions";

export default function ShowcaseScene3D({
  stage,
  paused,
  zoom,
  resetTick,
  reducedMotion,
  temperature = 2.0,
}: {
  stage: ShowcaseStageId;
  paused: boolean;
  zoom: number;
  resetTick: number;
  reducedMotion: boolean;
  temperature?: number;
}) {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const stateRef = useRef({ stage, paused, zoom, temperature, rotY: 0.35, rotX: 0.14 });
  const afterBarsRef = useRef<THREE.Mesh[]>([]);

  useEffect(() => {
    stateRef.current.stage = stage;
    stateRef.current.paused = paused;
    stateRef.current.zoom = zoom;
    stateRef.current.temperature = temperature;
    const scaled = computeScaledTransferProbs(temperature);
    afterBarsRef.current.forEach((mesh, i) => {
      const h = Math.max(0.03, scaled[i] * 2.5);
      mesh.scale.y = h;
      mesh.position.y = h / 2 - 0.9;
    });
  }, [stage, paused, zoom, temperature]);

  useEffect(() => {
    stateRef.current.rotY = 0.35;
    stateRef.current.rotX = 0.14;
  }, [resetTick]);

  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;

    const width = el.clientWidth || 640;
    const height = el.clientHeight || 360;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#faf9f5");

    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.set(0, 0.6, 5.2);

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "low-power" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    el.innerHTML = "";
    el.appendChild(renderer.domElement);

    const ambient = new THREE.AmbientLight(0xffffff, 1.05);
    scene.add(ambient);
    const keyLight = new THREE.DirectionalLight(0x83ebd1, 1.8);
    keyLight.position.set(4, 5, 4);
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0xdff7f1, 1.1);
    fillLight.position.set(-3, 2, 4);
    scene.add(fillLight);
    const rimLight = new THREE.DirectionalLight(0x284e6f, 1.0);
    rimLight.position.set(-4, 2, -3);
    scene.add(rimLight);

    const rootGroup = new THREE.Group();
    scene.add(rootGroup);

    const matNavy = new THREE.MeshPhysicalMaterial({ color: 0x142332, metalness: 0.25, roughness: 0.22, clearcoat: 0.9 });
    const matEmerald = new THREE.MeshPhysicalMaterial({ color: 0x087f70, metalness: 0.18, roughness: 0.18, transparent: true, opacity: 0.88, clearcoat: 1.0 });
    const matMint = new THREE.MeshPhysicalMaterial({ color: 0x49bfa3, metalness: 0.12, roughness: 0.2, transparent: true, opacity: 0.86, clearcoat: 0.9 });
    const matAmber = new THREE.MeshStandardMaterial({ color: 0x975500, roughness: 0.3 });
    const matCoral = new THREE.MeshStandardMaterial({ color: 0xaf4339, roughness: 0.3 });
    const matSlate = new THREE.MeshStandardMaterial({ color: 0x9aaab3, roughness: 0.45 });

    // Build 5 stage groups
    const groups: Record<ShowcaseStageId, THREE.Group> = {
      prism: new THREE.Group(),
      probabilities: new THREE.Group(),
      calibration: new THREE.Group(),
      conformal: new THREE.Group(),
      decisions: new THREE.Group(),
    };

    // 1. Optical V Prism (4 faceted cones/wings forming the Viveka V)
    const leftWing = new THREE.Mesh(new THREE.OctahedronGeometry(0.95, 0), matNavy);
    leftWing.scale.set(0.55, 1.5, 0.4);
    leftWing.position.set(-0.62, 0.1, 0);
    leftWing.rotation.z = 0.42;
    const rightWing = new THREE.Mesh(new THREE.OctahedronGeometry(0.95, 0), matEmerald);
    rightWing.scale.set(0.55, 1.5, 0.4);
    rightWing.position.set(0.62, 0.1, 0);
    rightWing.rotation.z = -0.42;
    const facetTop = new THREE.Mesh(new THREE.OctahedronGeometry(0.45, 0), matMint);
    facetTop.scale.set(1.15, 0.55, 0.45);
    facetTop.position.set(0, 0.52, 0.12);
    groups.prism.add(leftWing, rightWing, facetTop);

    // 2. Probability Landscape (4 candidate columns strictly proportional to 91/6/2/1%)
    const baseProbs = FLAGSHIP_TRANSFER_CALIBRATION_PROBS.map((item) => item.probability);
    const mats = [matEmerald, matAmber, matCoral, matSlate];
    baseProbs.forEach((p, i) => {
      const h = Math.max(0.03, p * 2.5);
      const col = new THREE.Mesh(new THREE.BoxGeometry(0.58, h, 0.58), mats[i]);
      col.position.set((i - 1.5) * 0.95, h / 2 - 1.0, 0);
      groups.probabilities.add(col);
    });

    // 3. Calibration Chamber (before 91/6/2/1 vs exact log-probability temperature-scaled bars)
    const initialScaled = computeScaledTransferProbs(stateRef.current.temperature);
    afterBarsRef.current = [];
    baseProbs.forEach((p, i) => {
      const bh = Math.max(0.03, p * 2.5);
      const ah = Math.max(0.03, initialScaled[i] * 2.5);
      const b = new THREE.Mesh(new THREE.BoxGeometry(0.28, bh, 0.4), matSlate);
      b.position.set((i - 1.5) * 1.05 - 0.16, bh / 2 - 0.9, 0);
      const a = new THREE.Mesh(new THREE.BoxGeometry(0.28, 1, 0.4), matEmerald);
      a.scale.y = ah;
      a.position.set((i - 1.5) * 1.05 + 0.16, ah / 2 - 0.9, 0);
      afterBarsRef.current.push(a);
      groups.calibration.add(b, a);
    });

    // 4. Conformal Prediction Space (wireframe set shell + included/excluded nodes)
    const shell = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1.25, 1),
      new THREE.MeshBasicMaterial({ color: 0x087f70, wireframe: true, transparent: true, opacity: 0.35 }),
    );
    const in1 = new THREE.Mesh(new THREE.SphereGeometry(0.28, 20, 20), matEmerald);
    in1.position.set(-0.35, 0.15, 0.1);
    const in2 = new THREE.Mesh(new THREE.SphereGeometry(0.22, 20, 20), matMint);
    in2.position.set(0.4, -0.2, 0.2);
    const out1 = new THREE.Mesh(new THREE.SphereGeometry(0.16, 16, 16), matSlate);
    out1.position.set(1.85, 0.5, -0.2);
    const out2 = new THREE.Mesh(new THREE.SphereGeometry(0.14, 16, 16), matSlate);
    out2.position.set(-1.9, -0.4, -0.2);
    groups.conformal.add(shell, in1, in2, out1, out2);

    // 5. Decision Junction (3 diverging pathway branches)
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 1.3, 16), matNavy);
    trunk.position.set(0, -0.85, 0);
    const bAccept = new THREE.Mesh(new THREE.BoxGeometry(0.22, 1.5, 0.22), matEmerald);
    bAccept.position.set(-0.9, 0.25, 0);
    bAccept.rotation.z = 0.6;
    const bClarify = new THREE.Mesh(new THREE.BoxGeometry(0.22, 1.5, 0.22), matAmber);
    bClarify.position.set(0, 0.42, 0);
    const bEscalate = new THREE.Mesh(new THREE.BoxGeometry(0.22, 1.5, 0.22), matCoral);
    bEscalate.position.set(0.9, 0.25, 0);
    bEscalate.rotation.z = -0.6;
    groups.decisions.add(trunk, bAccept, bClarify, bEscalate);

    (Object.keys(groups) as ShowcaseStageId[]).forEach((k) => rootGroup.add(groups[k]));

    // Pointer drag orbit
    let dragging = false;
    let lastX = 0;
    let lastY = 0;
    const onDown = (e: PointerEvent) => {
      dragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
    };
    const onMove = (e: PointerEvent) => {
      if (!dragging) return;
      stateRef.current.rotY += (e.clientX - lastX) * 0.01;
      stateRef.current.rotX = Math.max(-0.7, Math.min(0.7, stateRef.current.rotX + (e.clientY - lastY) * 0.008));
      lastX = e.clientX;
      lastY = e.clientY;
    };
    const onUp = () => {
      dragging = false;
    };
    renderer.domElement.addEventListener("pointerdown", onDown);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);

    const onResize = () => {
      if (!el) return;
      const w = el.clientWidth || 640;
      const h = el.clientHeight || 360;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener("resize", onResize);

    let rafId = 0;
    const tick = () => {
      const st = stateRef.current;
      (Object.keys(groups) as ShowcaseStageId[]).forEach((k) => {
        groups[k].visible = k === st.stage;
      });
      if (!st.paused && !reducedMotion && !dragging) {
        st.rotY += 0.0045;
      }
      rootGroup.rotation.y = st.rotY;
      rootGroup.rotation.x = st.rotX;
      camera.position.z = 5.2 / st.zoom;
      renderer.render(scene, camera);
      rafId = window.requestAnimationFrame(tick);
    };
    tick();

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", onResize);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      renderer.domElement.removeEventListener("pointerdown", onDown);
      renderer.dispose();
    };
  }, [reducedMotion]);

  return <div ref={mountRef} className="showcase-webgl-mount" aria-label={`Interactive 3D view: ${stage}`} />;
}
