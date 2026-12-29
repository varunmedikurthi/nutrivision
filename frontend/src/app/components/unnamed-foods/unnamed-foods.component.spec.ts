import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { Api } from '../../services/api.service';
import { UnnamedFoodsComponent } from './unnamed-foods.component';

describe('UnnamedFoodsComponent', () => {
  it('shows its content', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideRouter([]),
      { provide: Api, useValue: { about: async () => undefined, foods: async () => [], history: async () => ({ meals: [], page: 1, pages: 1, total: 0 }), summary: () => new Promise(() => {}) } }] });
    const fixture = TestBed.createComponent(UnnamedFoodsComponent), text = () => fixture.nativeElement.textContent as string;
    fixture.componentRef.setInput('foods', [{ id: 0, number: 1, finding: { food: { food_id: 1, name: 'Raita' }, alternatives: [] } }]);
    await fixture.whenStable();
    let name = '';
    fixture.componentInstance.picked.subscribe(e => name = e.food.name);
    fixture.nativeElement.querySelector('.chip').click();
    expect(name).toBe('Raita');
  });
});
