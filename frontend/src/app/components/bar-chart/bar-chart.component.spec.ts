import { calorieBar, dayLabels } from './bar-chart.component';
import { Summary } from '../../shared/types';

// jsdom has no canvas, so the drawing itself is checked in a browser. These check the data given to it.
describe('BarChartComponent data', () => {
  it('makes one bar for each value', () => { expect(calorieBar([100, 200]).data).toEqual([100, 200]); });
  it('names each day', () => { expect(dayLabels({ days: [{ date: '2026-12-29' }] } as unknown as Summary)[0]).toContain('29'); });
});
