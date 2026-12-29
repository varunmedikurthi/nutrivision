import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { Api } from '../../services/api.service';
import { Ui } from '../../services/ui.service';
import { ToastComponent } from './toast.component';

describe('ToastComponent', () => {
  it('shows its content', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideRouter([]),
      { provide: Api, useValue: { about: async () => undefined, foods: async () => [], history: async () => ({ meals: [], page: 1, pages: 1, total: 0 }), summary: () => new Promise(() => {}) } }] });
    const fixture = TestBed.createComponent(ToastComponent), text = () => fixture.nativeElement.textContent as string;
    await fixture.whenStable();
    TestBed.inject(Ui).toast('Meal deleted');
    await fixture.whenStable();
    expect(text()).toContain('Meal deleted');
  });
});
