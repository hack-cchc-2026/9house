# Web (Gustavo)

Next.js (App Router, TypeScript, Tailwind). Dos páginas (ver CLAUDE.md §10):

- `/`: landing para los jurados (por ahora, la portada).
- `/app`: bandeja del coordinador; el panel de la derecha es para el visor 3D.

```bash
cp .env.example .env.local   # NEXT_PUBLIC_API_BASE_URL apunta a la API
npm install
npm run dev                  # http://localhost:3000
```

Con `make api` corriendo en la raíz, la bandeja usa la API local.
