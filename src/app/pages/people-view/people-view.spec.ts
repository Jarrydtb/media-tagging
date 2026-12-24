import { ComponentFixture, TestBed } from '@angular/core/testing';
import { PeopleView } from './people-view';

describe('PeopleView', () => {
  let component: PeopleView;
  let fixture: ComponentFixture<PeopleView>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PeopleView]
    })
      .compileComponents();

    fixture = TestBed.createComponent(PeopleView);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
