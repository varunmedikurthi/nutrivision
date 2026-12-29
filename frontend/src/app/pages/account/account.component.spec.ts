import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { Api } from '../../services/api.service';
import { AccountComponent } from './account.component';

describe('AccountComponent', () => {
  it('shows its content', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideRouter([]),
      { provide: Api, useValue: { about: async () => undefined, foods: async () => [], history: async () => ({ meals: [], page: 1, pages: 1, total: 0 }), summary: () => new Promise(() => {}) } }] });
    const fixture = TestBed.createComponent(AccountComponent), text = () => fixture.nativeElement.textContent as string;
    fixture.componentRef.setInput('mode', 'register');
    await fixture.whenStable();
    expect(text()).toContain('Create an account');
    expect(fixture.nativeElement.querySelectorAll('input').length).toBe(3);
  });
});
