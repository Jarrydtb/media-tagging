import {Component, EventEmitter, Input, input, Output, signal} from '@angular/core';
import {PersonSearchResult, PersonSelectorComponent} from "../person-selector/person-selector";
import {ScanResult} from "../../sidecar.models";
import {SidecarService} from "../../services/sidecar.service";

@Component({
    imports: [
        PersonSelectorComponent
    ],
  selector: 'app-review-item',
  styleUrl: './review-item.css',
  templateUrl: './review-item.html',
})
export class ReviewItem {

    @Input() item: ScanResult | null = null;
    @Output() onCreate: EventEmitter<string> = new EventEmitter();

    people = signal<PersonSearchResult[]>([]);
    searching = signal(false);

    constructor(
        private sidecar: SidecarService,
    ) {}

    async searchPeople(query: string) {
        if (!query.trim()) {
            this.people.set([]);
            return;
        }

        this.searching.set(true);

        try {
            const response = await this.sidecar.call<{
                people: PersonSearchResult[];
            }>('person.search', { query });

            this.people.set(response.people);
        } catch (error) {
            console.error('Failed to search people:', error);
            this.people.set([]);
        } finally {
            this.searching.set(false);
        }
    }

    async createPerson(item: ScanResult, name: string){
        try {
            await this.sidecar.call<{
                person: PersonSearchResult;
            }>('person.create', { name: name, review_id: item.review_id });
            this.onCreate.emit()
        } catch (error) {
            console.error('Failed to create person:', error);
            this.people.set([]);
        } finally {
            this.searching.set(false);
        }
    }

    async assignPerson(item: ScanResult, person: PersonSearchResult){
        try {
            await this.sidecar.call<{status: string;}>('person.assign', { person_id: person.id, review_id: item.review_id });
            this.onCreate.emit()
        } catch (error) {
            console.error('Failed to assign person: ', error);
            this.people.set([]);
        } finally {
            this.searching.set(false);
        }
    }

    async acceptMatch(item: ScanResult){
        try {
            await this.sidecar.call<{status: string;}>('person.accept', { review_id: item.review_id });
            this.onCreate.emit()
        } catch (error) {
            console.error('Failed to accept match for person: ', error);
            this.people.set([]);
        } finally {
            this.searching.set(false);
        }
    }

}
