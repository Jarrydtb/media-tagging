import {Component, signal} from '@angular/core';
import {PeopleResponse, Person} from "./people-view.models";
import {Loader} from "../../components/loader/loader";
import {SearchBar} from "../../components/search-bar/search-bar";
import {SidecarService} from "../../services/sidecar.service";

@Component({
    imports: [
        Loader,
        SearchBar
    ],
  selector: 'app-people-view',
  styleUrl: './people-view.css',
  templateUrl: './people-view.html',
})
export class PeopleView {

    isLoading = signal<boolean>(false)
    people = signal<Person[]>([]);

    constructor(
        private sidecar: SidecarService,
    ) {}

    async ngOnInit() {
        await this.fetchPeople();
    }

    async fetchPeople() {
        this.isLoading.set(true);
        try {
            const response = await this.sidecar.call<PeopleResponse>("people.fetch", {limit: 10, offset: 0});
            this.people.set(response.people)
            console.log(response.people)
        } catch (e) {
            console.error(e);
        } finally {
            this.isLoading.set(false);
        }
    }
}
