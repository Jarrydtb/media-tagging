export interface Person {
    id: number;
    name: string;
    display_name: string;
    thumbnail: string;
    count: number;
}

export interface PeopleResponse {
    count: number;
    people: Person[]
}