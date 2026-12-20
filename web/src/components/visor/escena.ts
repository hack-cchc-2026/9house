// Escena 3D del visor: carga estructura y clima una sola vez, resalta en naranja los elementos
// de un choque y muestra alrededor solo lo cercano. Se importa de forma dinámica desde Visor.tsx
// para que three.js no pese en la carga de la página.
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

// Solo los modelos que chocan entre sí; arquitectura suma 16 MB y no aporta al choque.
const MODELOS = ["estructura", "clima"] as const;
type Especialidad = (typeof MODELOS)[number];

// Lo que se ve alrededor del choque, en metros.
const MARGEN_M = 2;
const DISTANCIA_MINIMA_M = 6;
// Dirección desde la que mira la cámara: en diagonal y desde arriba (Z es vertical en los IFC).
const DIRECCION_CAMARA = new THREE.Vector3(1, -1.2, 1.4).normalize();

const COLORES = { choque: 0xe0560b, estructura: 0x7d8a94, clima: 0x8fb0c9, fondo: 0xf4f6f5 };

export interface Pieza {
  mesh: THREE.Mesh;
  caja: THREE.Box3;
  especialidad: Especialidad;
}

export interface Modelos {
  piezas: Map<string, Pieza>;
  raices: THREE.Object3D[];
}

// La viga que cambió de alto: en el .glb está con su altura original y se estira hacia abajo.
export interface AjusteAltura {
  elemento: string;
  altura: number;
}

let pendiente: Promise<Modelos> | null = null;

export function cargarModelos(): Promise<Modelos> {
  pendiente ??= leerModelos().catch((e: unknown) => {
    pendiente = null; // permite reintentar si falló la red
    throw e;
  });
  return pendiente;
}

async function leerModelos(): Promise<Modelos> {
  const cargador = new GLTFLoader();
  const archivos = await Promise.all(MODELOS.map((m) => cargador.loadAsync(`/modelos/${m}.glb`)));
  const piezas = new Map<string, Pieza>();
  archivos.forEach((gltf, i) => {
    gltf.scene.traverse((objeto) => {
      if (!(objeto instanceof THREE.Mesh)) return;
      objeto.geometry.computeBoundingBox();
      const caja = objeto.geometry.boundingBox!.clone();
      piezas.set(objeto.name, { mesh: objeto, caja, especialidad: MODELOS[i] });
    });
  });
  return { piezas, raices: archivos.map((g) => g.scene) };
}

const MATERIALES = {
  choque: new THREE.MeshLambertMaterial({ color: COLORES.choque }),
  estructura: new THREE.MeshLambertMaterial({ color: COLORES.estructura, transparent: true, opacity: 0.22, depthWrite: false }),
  clima: new THREE.MeshLambertMaterial({ color: COLORES.clima, transparent: true, opacity: 0.12, depthWrite: false }),
};

export class Escena {
  private readonly renderer: THREE.WebGLRenderer;
  private readonly escena = new THREE.Scene();
  private readonly camara = new THREE.PerspectiveCamera(40, 1, 0.1, 2000);
  private readonly controles: OrbitControls;
  private readonly observador: ResizeObserver;
  private foco = new THREE.Box3();

  constructor(private readonly contenedor: HTMLElement, private readonly modelos: Modelos) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setClearColor(COLORES.fondo);
    this.renderer.domElement.style.display = "block";
    contenedor.appendChild(this.renderer.domElement);

    this.camara.up.set(0, 0, 1);
    this.escena.add(new THREE.HemisphereLight(0xffffff, 0x8899aa, 2.4));
    const sol = new THREE.DirectionalLight(0xffffff, 1.6);
    sol.position.set(1, -1, 2);
    this.escena.add(sol);
    modelos.raices.forEach((r) => this.escena.add(r));

    // Se dibuja solo cuando algo cambia: no hay un ciclo corriendo todo el tiempo.
    this.controles = new OrbitControls(this.camara, this.renderer.domElement);
    this.controles.addEventListener("change", this.dibujar);

    this.observador = new ResizeObserver(this.ajustarTamano);
    this.observador.observe(contenedor);
    this.ajustarTamano();
  }

  // Muestra el choque: devuelve cuántos de los elementos pedidos están en el modelo.
  mostrar(elementos: string[], ajuste?: AjusteAltura): number {
    const { piezas } = this.modelos;
    piezas.forEach(({ mesh }) => {
      mesh.scale.set(1, 1, 1);
      mesh.position.set(0, 0, 0);
    });

    const objetivo = elementos.filter((e) => piezas.has(e));
    const cajas = new Map<string, THREE.Box3>();
    objetivo.forEach((e) => cajas.set(e, piezas.get(e)!.caja.clone()));
    if (ajuste && cajas.has(ajuste.elemento)) cajas.set(ajuste.elemento, this.estirar(ajuste));

    const foco = new THREE.Box3();
    cajas.forEach((c) => foco.union(c));
    if (foco.isEmpty()) piezas.forEach((p) => p.especialidad === "estructura" && foco.union(p.caja));
    const cercano = foco.clone().expandByScalar(MARGEN_M);

    piezas.forEach((p, id) => {
      const enChoque = cajas.has(id);
      p.mesh.visible = enChoque || p.caja.intersectsBox(cercano);
      p.mesh.material = enChoque ? MATERIALES.choque : MATERIALES[p.especialidad];
      p.mesh.renderOrder = enChoque ? 1 : 0;
    });

    this.foco = foco;
    this.encuadrar(foco);
    return objetivo.length;
  }

  // Vuelve la cámara al choque después de girar o acercar.
  reiniciar() {
    this.encuadrar(this.foco);
  }

  destruir() {
    this.observador.disconnect();
    this.controles.removeEventListener("change", this.dibujar);
    this.controles.dispose();
    this.modelos.raices.forEach((r) => this.escena.remove(r));
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }

  // Estira la viga hacia abajo dejando fija su cara superior, como queda tras el cambio.
  private estirar({ elemento, altura }: AjusteAltura): THREE.Box3 {
    const { mesh, caja } = this.modelos.piezas.get(elemento)!;
    const original = caja.max.z - caja.min.z;
    const caja2 = caja.clone();
    if (original <= 0 || altura <= 0) return caja2;
    const escala = altura / original;
    mesh.scale.z = escala;
    mesh.position.z = caja.max.z * (1 - escala);
    caja2.min.z = caja.max.z - altura;
    return caja2;
  }

  private encuadrar(foco: THREE.Box3) {
    const centro = foco.getCenter(new THREE.Vector3());
    const tamano = foco.getSize(new THREE.Vector3()).length();
    const distancia = Math.max(DISTANCIA_MINIMA_M, tamano / (2 * Math.tan(THREE.MathUtils.degToRad(this.camara.fov / 2))) * 1.6);
    this.camara.position.copy(centro).addScaledVector(DIRECCION_CAMARA, distancia);
    this.controles.target.copy(centro);
    this.controles.update();
    this.dibujar();
  }

  private ajustarTamano = () => {
    const { clientWidth: ancho, clientHeight: alto } = this.contenedor;
    if (!ancho || !alto) return;
    this.renderer.setSize(ancho, alto);
    this.camara.aspect = ancho / alto;
    this.camara.updateProjectionMatrix();
    this.dibujar();
  };

  private dibujar = () => this.renderer.render(this.escena, this.camara);
}
