import { ComponentFixture, TestBed } from '@angular/core/testing';
import { FacesView } from './faces-view';

describe('FacesView', () => {
  let component: FacesView;
  let fixture: ComponentFixture<FacesView>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FacesView]
    })
      .compileComponents();

    fixture = TestBed.createComponent(FacesView);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
