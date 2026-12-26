import react from '@vitejs/plugin-react';
export default { plugins: [react()], base: './', build: { outDir: 'docs', chunkSizeWarningLimit: 1500 } };
