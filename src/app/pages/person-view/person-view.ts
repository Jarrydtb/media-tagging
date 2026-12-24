import {Component, inject, signal} from '@angular/core';
import {ActivatedRoute, Router} from "@angular/router";
import {IFacesView} from "../faces-view/faces-view.models";

@Component({
    imports: [
    ],
  selector: 'app-person-view',
  styleUrl: './person-view.css',
  templateUrl: './person-view.html',
})
export class PersonView {

  items: IFacesView[] = [];
  loading = false;
  error: string | null = null;

  constructor(
      private router: Router
  ) {
    this.route.paramMap.subscribe(params => {
      this.personId.set(params.get('id'));
    });
  }

  private route = inject(ActivatedRoute);

  personId = signal<string | null>('');



}
