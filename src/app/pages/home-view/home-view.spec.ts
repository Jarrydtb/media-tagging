import { ComponentFixture, TestBed } from '@angular/core/testing';
import { SidecarTestComponent } from './home-view';

describe('SidecarTest', () => {
  let component: SidecarTestComponent;
  let fixture: ComponentFixture<SidecarTestComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SidecarTestComponent]
    })
      .compileComponents();

    fixture = TestBed.createComponent(SidecarTestComponent);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
