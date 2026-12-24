import {ChangeDetectorRef, Component} from '@angular/core';
import {IFacesView} from "./faces-view.models";
import {Router} from "@angular/router";
import {SidecarService} from "../../services/sidecar.service";
@Component({
  imports: [],
  selector: 'app-faces-view',
  styleUrl: './faces-view.css',
  templateUrl: './faces-view.html',
})
export class FacesView {

  items: IFacesView[] = [];
  total = 0;

  loading = false;
  error: string | null = null;

  constructor(
      private sidecar: SidecarService,
      private cdr: ChangeDetectorRef,
      private router: Router
  ) {}

  ngOnInit(): void {
    this.loadFaces()
        .catch(e => {
          this.error = String(e);
          console.error(this.error);
        })
        .finally(() => {
          this.loading = false;
          console.log(this.items)
        });
  }

  async loadFaces(): Promise<void> {
    try {
      const response =
          await this.sidecar.call<IFacesView[]>(
              'list_faces',
              { limit: 20, offset: 0 }
          );
      this.items = [...response];
    } catch (error) {
      return Promise.reject(error);
    } finally {
      this.loading = false;
      this.cdr.markForCheck()
    }
  }

  onPersonClick(personId: string): void {
    this.router.navigate(['/person/' + personId]);
  }

}
