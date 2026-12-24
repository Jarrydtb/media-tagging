import { Component, EventEmitter, Input, Output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

export interface PersonSearchResult {
  id: number;
  name: string;
  display_name: string;
}

export interface PersonMatch {
  person_id: string;
  name: string;
  similarity: number;
}

@Component({
  selector: 'app-person-selector',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './person-selector.html',
  styleUrl: './person-selector.css'
})
export class PersonSelectorComponent {

  @Input() match: PersonMatch | null = null;
  @Input() people: PersonSearchResult[] = [];
  @Input() searching = false;

  @Output() search = new EventEmitter<string>();
  @Output() acceptMatch = new EventEmitter<void>();
  @Output() selectPerson = new EventEmitter<PersonSearchResult>();
  @Output() createPerson = new EventEmitter<string>();

  searchQuery = signal('');
  newPersonName = signal('');

  onSearch(value: string) {
    this.searchQuery.set(value);
    this.search.emit(value);
  }

  onCreatePerson() {
    const name = this.newPersonName().trim();

    if (!name) return;

    this.createPerson.emit(name);
  }

  select(person: PersonSearchResult) {
    this.selectPerson.emit(person);
  }
}