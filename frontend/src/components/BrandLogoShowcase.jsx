import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';

const SHELF_MARKS = [
  {
    id: 'forge-prism',
    name: 'Forge Prism',
    discipline: 'BrandForge Core',
    caption: 'Architectural graphite frame with a faceted terracotta forge core.',
    accent: '#c87046',
  },
  {
    id: 'apex-orbital',
    name: 'Apex Orbital',
    discipline: 'Motion & Space',
    caption: 'Brushed champagne gold rings orbiting a porcelain-ivory sphere.',
    accent: '#c4965a',
  },
  {
    id: 'kinetik-helix',
    name: 'Kinetik Helix',
    discipline: 'Generative Fluid',
    caption: 'Continuous sculpted copper ribbon signifying adaptive synthesis.',
    accent: '#b8623d',
  },
  {
    id: 'monolith-hex',
    name: 'Monolith Hex',
    discipline: 'Precision Security',
    caption: 'Chamfered smoked-obsidian hexagon framing a warm amber core.',
    accent: '#d69745',
  },
  {
    id: 'flora-bloom',
    name: 'Flora Bloom',
    discipline: 'Editorial Craft',
    caption: 'Five sculpted blush-ceramic petals anchored by a brushed brass stamen.',
    accent: '#df7b9d',
  },
  {
    id: 'quantum-lattice',
    name: 'Quantum Lattice',
    discipline: 'AI Architecture',
    caption: 'Frosted crystal octahedron encased in dual brushed titanium bands.',
    accent: '#5d86a8',
  },
];

/**
 * Generates a high-resolution (1024x1024) procedural walnut woodgrain + roughness texture.
 */
function createWalnutTextures() {
  const size = 1024;
  const colorCanvas = document.createElement('canvas');
  colorCanvas.width = size;
  colorCanvas.height = size;
  const cCtx = colorCanvas.getContext('2d');

  const roughCanvas = document.createElement('canvas');
  roughCanvas.width = size;
  roughCanvas.height = size;
  const rCtx = roughCanvas.getContext('2d');

  // Rich warm walnut base
  cCtx.fillStyle = '#3b281e';
  cCtx.fillRect(0, 0, size, size);

  rCtx.fillStyle = '#787878';
  rCtx.fillRect(0, 0, size, size);

  for (let y = 0; y < size; y += 2) {
    const wave = Math.sin(y * 0.018) * 16 + Math.cos(y * 0.047) * 6;
    const tone = Math.sin((y + wave) * 0.055) * 0.5 + 0.5;
    const r = Math.round(46 + tone * 30);
    const g = Math.round(30 + tone * 20);
    const b = Math.round(22 + tone * 14);
    cCtx.fillStyle = `rgba(${r}, ${g}, ${b}, 0.55)`;
    cCtx.fillRect(0, y, size, 2);

    const rv = Math.round(92 + tone * 46);
    rCtx.fillStyle = `rgb(${rv}, ${rv}, ${rv})`;
    rCtx.fillRect(0, y, size, 2);
  }

  // Subtle fine horizontal pore streaks for photoreal tactile wood depth
  for (let i = 0; i < 650; i++) {
    const px = Math.random() * size;
    const py = Math.random() * size;
    const len = 30 + Math.random() * 140;
    cCtx.fillStyle = i % 2 === 0 ? 'rgba(24, 15, 10, 0.24)' : 'rgba(110, 76, 54, 0.14)';
    cCtx.fillRect(px, py, len, 1.5);
  }

  const map = new THREE.CanvasTexture(colorCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;

  const roughnessMap = new THREE.CanvasTexture(roughCanvas);
  roughnessMap.anisotropy = 8;
  roughnessMap.wrapS = THREE.RepeatWrapping;
  roughnessMap.wrapT = THREE.RepeatWrapping;

  return { map, roughnessMap };
}

/**
 * Generates a fine 512x512 brushed micro-grain bump texture for metal & ceramic marks.
 */
function createMicroGrainTexture() {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#808080';
  ctx.fillRect(0, 0, size, size);

  for (let i = 0; i < 4200; i++) {
    const x = Math.random() * size;
    const y = Math.random() * size;
    const w = 8 + Math.random() * 44;
    const v = 110 + Math.floor(Math.random() * 38);
    ctx.fillStyle = `rgba(${v}, ${v}, ${v}, 0.35)`;
    ctx.fillRect(x, y, w, 1);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 2);
  return tex;
}

/**
 * Creates a soft architectural studio HDRI-like environment texture via PMREMGenerator.
 */
function createStudioEnvironment(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();

  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0xf4ede3);

  const panelGeo = new THREE.PlaneGeometry(1, 1);
  const addSoftbox = (color, intensity, pos, scale, rotY = 0, rotX = 0) => {
    const mat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(color).multiplyScalar(intensity),
      side: THREE.DoubleSide,
    });
    const mesh = new THREE.Mesh(panelGeo, mat);
    mesh.position.set(...pos);
    mesh.scale.set(...scale);
    mesh.rotation.set(rotX, rotY, 0);
    envScene.add(mesh);
  };

  // Warm overhead diffused softbox + cool side fill + terracotta bounce
  addSoftbox('#fffaf2', 3.4, [0, 8, 2], [14, 10, 1], 0, Math.PI / 2);
  addSoftbox('#ffefe0', 2.4, [8, 3, 5], [8, 8, 1], -Math.PI / 3, 0);
  addSoftbox('#e8eef7', 1.8, [-8, 4, 4], [8, 8, 1], Math.PI / 3, 0);
  addSoftbox('#f6d7c7', 1.5, [0, -5, 4], [12, 6, 1], 0, -Math.PI / 2.2);

  const envRT = pmrem.fromScene(envScene, 0.04);
  panelGeo.dispose();
  envScene.traverse((obj) => {
    if (obj.material) obj.material.dispose();
  });
  pmrem.dispose();

  return envRT;
}

function buildLogoSculpture(index, mats, geosToDispose) {
  const group = new THREE.Group();
  const track = (geo) => {
    geosToDispose.push(geo);
    return geo;
  };

  if (index === 0) {
    // 1. Forge Prism (BrandForge Core)
    const outer = new THREE.Mesh(track(new THREE.TorusGeometry(0.42, 0.042, 28, 72)), mats.obsidian);
    const core = new THREE.Mesh(track(new THREE.OctahedronGeometry(0.24, 0)), mats.terracotta);
    core.scale.set(0.84, 1.22, 0.62);
    const orbit = new THREE.Mesh(track(new THREE.TorusGeometry(0.51, 0.016, 16, 72)), mats.brass);
    orbit.rotation.set(Math.PI / 3.1, -Math.PI / 7, 0);
    const spark = new THREE.Mesh(track(new THREE.OctahedronGeometry(0.065, 0)), mats.sakura);
    spark.position.set(0.51, 0, 0);
    orbit.add(spark);
    group.add(outer, core, orbit);
  } else if (index === 1) {
    // 2. Apex Orbital
    const sphere = new THREE.Mesh(track(new THREE.SphereGeometry(0.21, 36, 36)), mats.ivory);
    const ringA = new THREE.Mesh(track(new THREE.TorusGeometry(0.39, 0.032, 24, 72)), mats.brass);
    ringA.rotation.set(Math.PI / 3.4, Math.PI / 5, 0);
    const ringB = new THREE.Mesh(track(new THREE.TorusGeometry(0.32, 0.022, 20, 72)), mats.terracotta);
    ringB.rotation.set(-Math.PI / 3.6, -Math.PI / 4, 0);
    group.add(sphere, ringA, ringB);
  } else if (index === 2) {
    // 3. Kinetik Helix
    const knot = new THREE.Mesh(track(new THREE.TorusKnotGeometry(0.24, 0.068, 128, 24, 2, 3)), mats.copper);
    const halo = new THREE.Mesh(track(new THREE.TorusGeometry(0.45, 0.018, 16, 72)), mats.obsidian);
    halo.rotation.x = Math.PI / 2.3;
    group.add(knot, halo);
  } else if (index === 3) {
    // 4. Monolith Hex
    const hexFrame = new THREE.Mesh(track(new THREE.TorusGeometry(0.4, 0.055, 24, 6)), mats.obsidian);
    hexFrame.rotation.z = Math.PI / 6;
    const innerCube = new THREE.Mesh(track(new THREE.BoxGeometry(0.28, 0.28, 0.28)), mats.brass);
    innerCube.rotation.set(Math.PI / 4, Math.PI / 4, 0);
    const bevelRing = new THREE.Mesh(track(new THREE.TorusGeometry(0.28, 0.018, 16, 48)), mats.ivory);
    group.add(hexFrame, innerCube, bevelRing);
  } else if (index === 4) {
    // 5. Flora Bloom
    const petalGeo = track(new THREE.SphereGeometry(0.17, 24, 24));
    for (let p = 0; p < 5; p++) {
      const a = (p * Math.PI * 2) / 5;
      const petal = new THREE.Mesh(petalGeo, mats.sakura);
      petal.scale.set(0.78, 1.35, 0.42);
      petal.position.set(Math.cos(a) * 0.23, Math.sin(a) * 0.23, 0);
      petal.rotation.z = a - Math.PI / 2;
      petal.rotation.x = 0.22;
      group.add(petal);
    }
    const stamen = new THREE.Mesh(track(new THREE.SphereGeometry(0.11, 24, 24)), mats.brass);
    const outerLoop = new THREE.Mesh(track(new THREE.TorusGeometry(0.46, 0.016, 16, 72)), mats.terracotta);
    group.add(stamen, outerLoop);
  } else {
    // 6. Quantum Lattice
    const crystal = new THREE.Mesh(track(new THREE.IcosahedronGeometry(0.24, 0)), mats.glassBlue);
    const bandA = new THREE.Mesh(track(new THREE.TorusGeometry(0.38, 0.028, 22, 72)), mats.titanium);
    bandA.rotation.y = Math.PI / 4;
    const bandB = new THREE.Mesh(track(new THREE.TorusGeometry(0.38, 0.028, 22, 72)), mats.titanium);
    bandB.rotation.y = -Math.PI / 4;
    const centerDot = new THREE.Mesh(track(new THREE.OctahedronGeometry(0.11, 0)), mats.brass);
    group.add(crystal, bandA, bandB, centerDot);
  }

  group.traverse((child) => {
    if (child.isMesh) {
      child.castShadow = true;
      child.receiveShadow = true;
    }
  });

  return group;
}

function FallbackMarksRow() {
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 24,
        flexWrap: 'wrap',
        padding: 32,
      }}
    >
      {SHELF_MARKS.map((m) => (
        <div
          key={m.id}
          style={{
            width: 72,
            height: 72,
            borderRadius: 18,
            background: '#ffffff',
            border: `2px solid ${m.accent}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: 600,
            fontSize: 12,
            color: '#231f1d',
          }}
        >
          {m.name.split(' ')[0]}
        </div>
      ))}
    </div>
  );
}

export function BrandLogoShowcase() {
  const mountRef = useRef(null);
  const [webglFailed, setWebglFailed] = useState(false);
  const [activeIdx, setActiveIdx] = useState(0);
  const [hoveredIdx, setHoveredIdx] = useState(-1);

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return undefined;

    let renderer;
    let rafId = 0;

    try {
      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: 'high-performance',
      });
    } catch {
      setWebglFailed(true);
      return undefined;
    }

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100);
    camera.position.set(0, 0.92, 7.5);
    camera.lookAt(0, 0.04, 0);

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.06;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.appendChild(renderer.domElement);

    const envRT = createStudioEnvironment(renderer);
    scene.environment = envRT.texture;

    const { map: walnutMap, roughnessMap: walnutRoughMap } = createWalnutTextures();
    const grainBumpMap = createMicroGrainTexture();

    // High-res PBR Material Palette
    const mats = {
      walnut: new THREE.MeshStandardMaterial({
        map: walnutMap,
        roughnessMap: walnutRoughMap,
        bumpMap: walnutRoughMap,
        bumpScale: 0.012,
        roughness: 0.52,
        metalness: 0.08,
        envMapIntensity: 0.85,
      }),
      brass: new THREE.MeshPhysicalMaterial({
        color: 0xd4a36a,
        metalness: 0.92,
        roughness: 0.22,
        bumpMap: grainBumpMap,
        bumpScale: 0.004,
        clearcoat: 0.45,
        clearcoatRoughness: 0.18,
        envMapIntensity: 1.45,
      }),
      terracotta: new THREE.MeshPhysicalMaterial({
        color: 0xc87046,
        metalness: 0.18,
        roughness: 0.26,
        bumpMap: grainBumpMap,
        bumpScale: 0.006,
        clearcoat: 0.72,
        clearcoatRoughness: 0.14,
        envMapIntensity: 1.25,
      }),
      copper: new THREE.MeshPhysicalMaterial({
        color: 0xb9643d,
        metalness: 0.88,
        roughness: 0.2,
        bumpMap: grainBumpMap,
        bumpScale: 0.005,
        clearcoat: 0.5,
        clearcoatRoughness: 0.12,
        envMapIntensity: 1.45,
      }),
      obsidian: new THREE.MeshPhysicalMaterial({
        color: 0x201c1a,
        metalness: 0.55,
        roughness: 0.24,
        bumpMap: grainBumpMap,
        bumpScale: 0.004,
        clearcoat: 0.8,
        clearcoatRoughness: 0.1,
        envMapIntensity: 1.3,
      }),
      ivory: new THREE.MeshPhysicalMaterial({
        color: 0xf7f2ea,
        metalness: 0.06,
        roughness: 0.18,
        clearcoat: 0.85,
        clearcoatRoughness: 0.09,
        envMapIntensity: 1.2,
      }),
      sakura: new THREE.MeshPhysicalMaterial({
        color: 0xe68cab,
        metalness: 0.1,
        roughness: 0.26,
        bumpMap: grainBumpMap,
        bumpScale: 0.004,
        clearcoat: 0.7,
        clearcoatRoughness: 0.14,
        envMapIntensity: 1.25,
      }),
      titanium: new THREE.MeshPhysicalMaterial({
        color: 0xc9cfd6,
        metalness: 0.9,
        roughness: 0.24,
        bumpMap: grainBumpMap,
        bumpScale: 0.005,
        clearcoat: 0.35,
        clearcoatRoughness: 0.2,
        envMapIntensity: 1.4,
      }),
      glassBlue: new THREE.MeshPhysicalMaterial({
        color: 0x7ba5c7,
        metalness: 0.15,
        roughness: 0.1,
        transmission: 0.55,
        thickness: 0.6,
        ior: 1.48,
        clearcoat: 1.0,
        clearcoatRoughness: 0.05,
        envMapIntensity: 1.6,
      }),
      plinth: new THREE.MeshStandardMaterial({
        color: 0x2a1f19,
        roughness: 0.45,
        metalness: 0.22,
      }),
    };

    // Studio Lights
    const ambient = new THREE.AmbientLight(0xfff7ee, 0.65);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0xfff4e6, 2.1);
    keyLight.position.set(3.5, 6.5, 5.2);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(2048, 2048);
    keyLight.shadow.camera.near = 1;
    keyLight.shadow.camera.far = 20;
    keyLight.shadow.camera.left = -5.5;
    keyLight.shadow.camera.right = 5.5;
    keyLight.shadow.camera.top = 3.5;
    keyLight.shadow.camera.bottom = -3.5;
    keyLight.shadow.bias = -0.0005;
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight(0xf6cddc, 0.95);
    rimLight.position.set(-5, 2.5, -2.5);
    scene.add(rimLight);

    // Master Shelf Group (gently reacts to horizontal drag & hover parallax)
    const shelfGroup = new THREE.Group();
    shelfGroup.position.set(0, 0.06, 0);
    scene.add(shelfGroup);

    const geosToDispose = [];
    const trackGeo = (geo) => {
      geosToDispose.push(geo);
      return geo;
    };

    // Architectural Smoked Walnut Shelf + Brushed Brass Front Trim
    const shelfBoard = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(8.5, 0.16, 1.35)), mats.walnut);
    shelfBoard.position.set(0, -0.58, 0);
    shelfBoard.receiveShadow = true;
    shelfBoard.castShadow = true;
    shelfGroup.add(shelfBoard);

    const brassLip = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(8.52, 0.032, 0.045)), mats.brass);
    brassLip.position.set(0, -0.515, 0.66);
    brassLip.receiveShadow = true;
    shelfGroup.add(brassLip);

    // Build 6 Sculptural Brand Marks positioned across the shelf
    const markSlots = [];
    const hitTargets = [];
    const spacing = 1.36;
    const startX = -((SHELF_MARKS.length - 1) * spacing) / 2;

    SHELF_MARKS.forEach((meta, idx) => {
      const slotGroup = new THREE.Group();
      const x = startX + idx * spacing;
      slotGroup.position.set(x, -0.04, 0.05);

      // Matte plinth disc seated on walnut shelf
      const basePlinth = new THREE.Mesh(
        trackGeo(new THREE.CylinderGeometry(0.36, 0.4, 0.045, 40)),
        mats.plinth
      );
      basePlinth.position.set(0, -0.44, 0);
      basePlinth.receiveShadow = true;
      basePlinth.castShadow = true;
      slotGroup.add(basePlinth);

      // Subtle brass accent collar on plinth
      const collar = new THREE.Mesh(
        trackGeo(new THREE.TorusGeometry(0.37, 0.009, 12, 48)),
        mats.brass
      );
      collar.rotation.x = Math.PI / 2;
      collar.position.set(0, -0.42, 0);
      slotGroup.add(collar);

      // Sculptural 3D mark floating smoothly above plinth
      const sculpture = buildLogoSculpture(idx, mats, geosToDispose);
      sculpture.position.set(0, 0.12, 0);
      sculpture.userData.markIndex = idx;
      slotGroup.add(sculpture);

      // Invisible generous raycast hitbox for crisp hover/click selection
      const hitMesh = new THREE.Mesh(
        trackGeo(new THREE.BoxGeometry(1.15, 1.45, 1.0)),
        new THREE.MeshBasicMaterial({ visible: false })
      );
      hitMesh.position.set(0, 0.08, 0);
      hitMesh.userData.markIndex = idx;
      slotGroup.add(hitMesh);
      hitTargets.push(hitMesh);

      shelfGroup.add(slotGroup);
      markSlots.push({
        idx,
        meta,
        slotGroup,
        sculpture,
        baseY: 0.12,
        hoverLift: 0,
        spinOffset: idx * 0.75,
        extraSpin: 0,
      });
    });

    const resize = () => {
      const w = container.clientWidth || 880;
      const h = container.clientHeight || 440;
      camera.aspect = w / h;
      // Pull camera slightly back on narrower viewports so all 6 marks remain framed cleanly
      camera.position.z = w < 620 ? 10.6 : w < 800 ? 8.6 : 7.5;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
    };
    resize();

    const raycaster = new THREE.Raycaster();
    const pointerNDC = new THREE.Vector2(-9, -9);

    let isDragging = false;
    let dragDist = 0;
    let lastX = 0;
    let lastY = 0;
    let shelfYaw = 0;
    let shelfPitch = 0.04;
    let velYaw = 0;
    let currentHover = -1;
    let currentActive = 0;

    const el = renderer.domElement;
    el.style.width = '100%';
    el.style.height = '100%';
    el.style.display = 'block';
    el.style.cursor = 'grab';
    el.style.touchAction = 'pan-y';

    const pickMark = (clientX, clientY) => {
      const rect = el.getBoundingClientRect();
      if (!rect.width || !rect.height) return -1;
      pointerNDC.x = ((clientX - rect.left) / rect.width) * 2 - 1;
      pointerNDC.y = -((clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointerNDC, camera);
      const hits = raycaster.intersectObjects(hitTargets, false);
      if (hits.length > 0) {
        return hits[0].object.userData.markIndex ?? -1;
      }
      return -1;
    };

    const onPointerDown = (e) => {
      isDragging = true;
      dragDist = 0;
      lastX = e.clientX;
      lastY = e.clientY;
      el.style.cursor = 'grabbing';
      el.setPointerCapture?.(e.pointerId);
    };

    const onPointerMove = (e) => {
      const rect = el.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        pointerNDC.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointerNDC.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      }

      if (isDragging) {
        const dx = e.clientX - lastX;
        const dy = e.clientY - lastY;
        dragDist += Math.hypot(dx, dy);
        lastX = e.clientX;
        lastY = e.clientY;
        velYaw = dx * 0.0035;
        shelfYaw = Math.max(-0.34, Math.min(0.34, shelfYaw + velYaw));
        shelfPitch = Math.max(-0.14, Math.min(0.2, shelfPitch + dy * 0.002));
        return;
      }

      const picked = pickMark(e.clientX, e.clientY);
      if (picked !== currentHover) {
        currentHover = picked;
        setHoveredIdx(picked);
        el.style.cursor = picked >= 0 ? 'pointer' : 'grab';
      }
    };

    const onPointerUp = (e) => {
      const wasClick = dragDist < 6;
      isDragging = false;
      el.releasePointerCapture?.(e.pointerId);
      if (wasClick) {
        const picked = pickMark(e.clientX, e.clientY);
        if (picked >= 0) {
          currentActive = picked;
          setActiveIdx(picked);
          markSlots[picked].extraSpin += Math.PI * 2;
        }
      }
      el.style.cursor = currentHover >= 0 ? 'pointer' : 'grab';
    };

    const onPointerLeave = () => {
      isDragging = false;
      pointerNDC.set(0, 0);
      currentHover = -1;
      setHoveredIdx(-1);
      el.style.cursor = 'grab';
    };

    el.addEventListener('pointerdown', onPointerDown);
    el.addEventListener('pointermove', onPointerMove);
    el.addEventListener('pointerup', onPointerUp);
    el.addEventListener('pointerleave', onPointerLeave);
    window.addEventListener('resize', resize, { passive: true });

    let prev = performance.now();
    const animate = (now) => {
      const dt = Math.min(0.05, Math.max(0.001, (now - prev) / 1000));
      prev = now;
      const t = now * 0.001;

      if (!isDragging) {
        const targetYaw = pointerNDC.x > -2 ? pointerNDC.x * 0.14 : 0;
        const targetPitch = pointerNDC.y > -2 ? 0.04 + pointerNDC.y * 0.06 : 0.04;
        shelfYaw += (targetYaw - shelfYaw) * Math.min(1, dt * 3.5);
        shelfPitch += (targetPitch - shelfPitch) * Math.min(1, dt * 3.5);
      }

      shelfGroup.rotation.y += (shelfYaw - shelfGroup.rotation.y) * Math.min(1, dt * 7);
      shelfGroup.rotation.x += (shelfPitch - shelfGroup.rotation.x) * Math.min(1, dt * 7);

      // Animate every mark on the shelf cleanly at 60fps
      for (const slot of markSlots) {
        const isHovered = slot.idx === currentHover;
        const isSelected = slot.idx === currentActive;
        const targetLift = isHovered ? 0.2 : isSelected ? 0.09 : 0;
        const targetScale = isHovered ? 1.15 : isSelected ? 1.07 : 1.0;

        slot.hoverLift += (targetLift - slot.hoverLift) * Math.min(1, dt * 8);
        const s = slot.sculpture.scale.x + (targetScale - slot.sculpture.scale.x) * Math.min(1, dt * 8);
        slot.sculpture.scale.setScalar(s);

        // Smooth decay on click-spin impulse
        const spinStep = slot.extraSpin * Math.min(1, dt * 5);
        slot.extraSpin -= spinStep;
        slot.spinOffset += (isHovered ? 0.85 : 0.34) * dt + spinStep;

        slot.sculpture.position.y =
          slot.baseY + slot.hoverLift + Math.sin(t * 1.45 + slot.idx * 0.9) * 0.032;
        slot.sculpture.rotation.y = slot.spinOffset;
        slot.sculpture.rotation.x = Math.sin(t * 0.9 + slot.idx) * 0.08 + (isHovered ? 0.12 : 0);
      }

      renderer.render(scene, camera);
      rafId = window.requestAnimationFrame(animate);
    };

    rafId = window.requestAnimationFrame(animate);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener('resize', resize);
      el.removeEventListener('pointerdown', onPointerDown);
      el.removeEventListener('pointermove', onPointerMove);
      el.removeEventListener('pointerup', onPointerUp);
      el.removeEventListener('pointerleave', onPointerLeave);
      geosToDispose.forEach((g) => g.dispose());
      Object.values(mats).forEach((m) => m.dispose());
      hitTargets.forEach((h) => h.material.dispose());
      walnutMap.dispose();
      walnutRoughMap.dispose();
      grainBumpMap.dispose();
      envRT.dispose();
      renderer.dispose();
      if (el.parentNode === container) container.removeChild(el);
    };
  }, []);

  const displayMark = SHELF_MARKS[hoveredIdx >= 0 ? hoveredIdx : activeIdx] || SHELF_MARKS[0];

  return (
    <div className="shader-frame" aria-label="Interactive BrandForge 3D Logo Shelf">
      {/* Three.js High-Res PBR Canvas Mount */}
      <div
        ref={mountRef}
        style={{
          position: 'absolute',
          inset: 0,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        {webglFailed && <FallbackMarksRow />}
      </div>

      {/* Minimal Editorial Frame Overlay */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          pointerEvents: 'none',
          padding: '20px 26px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
        }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 12,
            flexWrap: 'wrap',
          }}
        >
          <span
            style={{
              fontFamily: "'Inter', sans-serif",
              fontSize: 11,
              fontWeight: 600,
              letterSpacing: '0.14em',
              textTransform: 'uppercase',
              color: '#5C5149',
            }}
          >
            BrandForge · Signature Collection
          </span>
          <span
            style={{
              fontFamily: "'Inter', sans-serif",
              fontSize: 11,
              fontWeight: 500,
              color: '#7A6D64',
            }}
          >
            6 Sculpted Marks · Click or drag shelf
          </span>
        </div>

        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-end',
            gap: 16,
            flexWrap: 'wrap',
          }}
        >
          <div>
            <div
              className="editorial-display"
              style={{
                fontSize: 'clamp(22px, 2.5vw, 29px)',
                lineHeight: 1.1,
                color: '#1F1A17',
                fontWeight: 400,
              }}
            >
              {displayMark.name}{' '}
              <span style={{ color: displayMark.accent }}>· {displayMark.discipline}</span>
            </div>
            <p
              style={{
                margin: '4px 0 0',
                fontFamily: "'Inter', sans-serif",
                fontSize: 12.5,
                lineHeight: 1.4,
                color: '#5C5149',
              }}
            >
              {displayMark.caption}
            </p>
          </div>

          <span
            style={{
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: 10.5,
              fontWeight: 500,
              letterSpacing: '0.1em',
              textTransform: 'uppercase',
              color: '#5C5149',
              padding: '5px 10px',
              borderRadius: 3,
              background: 'rgba(247, 246, 242, 0.86)',
              border: '1px solid rgba(26, 25, 23, 0.14)',
            }}
          >
            Hover or click mark
          </span>
        </div>
      </div>
    </div>
  );
}

export default BrandLogoShowcase;
