import { ApplicationConfig, inject, provideAppInitializer } from '@angular/core';
import { provideRouter } from '@angular/router';
import { getCurrentWindow } from '@tauri-apps/api/window';
import { routes } from './app.routes';
import { SidecarService } from './services/sidecar.service';

export const appConfig: ApplicationConfig = {
  providers: [
    provideRouter(routes),
    provideAppInitializer(async () => {
      const sidecar = inject(SidecarService);

      // 1. Initialize Python sidecar process
      await sidecar.init();

      // 2. Cleanly shut down sidecar when Tauri window closes
      const appWindow = getCurrentWindow();
      await appWindow.onCloseRequested(async (event) => {
        event.preventDefault();
        try {
          await sidecar.shutdown();
        } finally {
          await appWindow.destroy();
        }
      });
    })
  ]
};