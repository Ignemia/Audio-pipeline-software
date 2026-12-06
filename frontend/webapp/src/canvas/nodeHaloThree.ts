import * as THREE from 'three';

export class AmbientFieldRenderer {
  private renderer: THREE.WebGLRenderer | null = null;
  private scene: THREE.Scene | null = null;
  private camera: THREE.PerspectiveCamera | null = null;
  private points: THREE.Points | null = null;
  private rafId = 0;
  private level = 0.08;

  public mount(container: HTMLElement): void {
    try {
      const width = Math.max(320, container.clientWidth);
      const height = Math.max(240, container.clientHeight);
      this.scene = new THREE.Scene();
      this.camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
      this.camera.position.z = 22;

      this.renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
      this.renderer.setSize(width, height);
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      this.renderer.domElement.className = 'ra-canvas-three';
      container.appendChild(this.renderer.domElement);

      const count = 180;
      const positions = new Float32Array(count * 3);
      for (let i = 0; i < count; i++) {
        positions[i * 3] = (Math.random() - 0.5) * 34;
        positions[i * 3 + 1] = (Math.random() - 0.5) * 18;
        positions[i * 3 + 2] = (Math.random() - 0.5) * 10;
      }
      const geom = new THREE.BufferGeometry();
      geom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
      const mat = new THREE.PointsMaterial({ color: 0x5e72e4, size: 0.16, transparent: true, opacity: 0.28 });
      this.points = new THREE.Points(geom, mat);
      this.scene.add(this.points);

      const animate = (t: number): void => {
        if (!this.renderer || !this.scene || !this.camera || !this.points) return;
        this.points.rotation.y = t * 0.00004 * (1 + this.level * 2);
        this.points.rotation.x = Math.sin(t * 0.0002) * 0.06;
        this.renderer.render(this.scene, this.camera);
        this.rafId = requestAnimationFrame(animate);
      };
      this.rafId = requestAnimationFrame(animate);
    } catch {
      // Headless or software environments without WebGL gracefully degrade
    }
  }

  public setEnergy(normalized: number): void {
    this.level = Math.max(0.02, Math.min(1, normalized));
  }

  public dispose(): void {
    if (this.rafId) cancelAnimationFrame(this.rafId);
    this.renderer?.dispose();
    this.renderer = null;
  }
}
