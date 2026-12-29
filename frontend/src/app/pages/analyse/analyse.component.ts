import { Component, ElementRef, HostListener, OnDestroy, computed, inject, signal, viewChild } from '@angular/core';
import { Router } from '@angular/router';
import { Api } from '../../services/api.service';
import { CapitalPipe, GramsPipe, MACROS, MEALS, WholePipe, isoDate } from '../../shared/format';
import { Unnamed, UnnamedFoodsComponent } from '../../components/unnamed-foods/unnamed-foods.component';
import { Ui } from '../../services/ui.service';
import { Box, Finding, Food, MealType, Nutrients, WeightSource } from '../../shared/types';

interface Row {
  id: number; color: string; food: Food; original: number; confidence: number | null; state?: Finding['state'];
  alternatives: Finding['alternatives']; boxes: Box[]; count: number; weight: number; weight_source: WeightSource; proof?: string; low?: number; high?: number;
}
type Point = [number, number];
const COLORS = ['#f0b429', '#7fb56d', '#df7459', '#ab92d0', '#6fc3d6', '#f29ac0', '#c5d86d', '#e8c9a0'];
const LIMIT = 10 * 2 ** 20;
const nutrients = (r: Row) => Object.fromEntries(Object.entries(r.food.per_100g).map(([k, v]) => [k, v * r.weight / 100])) as Nutrients;
const ordered = (a: Point, b: Point): Box => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])];

@Component({
  selector: 'app-analyse',
  imports: [WholePipe, GramsPipe, CapitalPipe, UnnamedFoodsComponent],
  templateUrl: './analyse.component.html',
  styleUrl: './analyse.component.css',
})
export class AnalyseComponent implements OnDestroy {
  private readonly api = inject(Api);
  private readonly ui = inject(Ui);
  private readonly router = inject(Router);
  private readonly stage = viewChild<ElementRef<HTMLElement>>('stage');
  private readonly video = viewChild<ElementRef<HTMLVideoElement>>('video');

  protected readonly step = signal<'start' | 'camera' | 'photo' | 'result'>('start');
  protected readonly photo = signal<string | null>(null);
  protected readonly heatmap = signal('');
  protected readonly showHeat = signal(false);
  protected readonly busy = signal(false);
  protected readonly over = signal(false);
  protected readonly verdict = signal('');
  protected readonly rows = signal<Row[]>([]);
  protected readonly unnamed = signal<Unnamed[]>([]);
  protected readonly tool = signal<'box' | 'line' | null>(null);
  protected readonly line = signal<Box | null>(null);
  protected readonly draft = signal<Box | null>(null);
  protected readonly length = signal(27);
  protected readonly saving = signal(false);
  protected readonly stream = signal<MediaStream | null>(null);
  protected readonly macros = MACROS;
  protected readonly mealTypes = MEALS;
  protected readonly today = isoDate();
  protected readonly date = signal(this.today);
  protected readonly type = signal<MealType>((h => h < 11 ? 'breakfast' : h < 16 ? 'lunch' : h < 19 ? 'snack' : 'dinner')(new Date().getHours()));
  protected readonly references = [['27', 'Dinner plate, 27 cm across'], ['30', 'Thali, 30 cm across'], ['19', 'Quarter plate, 19 cm across'], ['10', 'Katori, 10 cm across'], ['15', 'Tablespoon, 15 cm long'], ['8.56', 'Bank card, 8.56 cm long'], ['2.7', '₹10 coin, 2.7 cm across'], ['', 'Something else']];
  protected readonly nutrientsOf = nutrients;
  protected readonly totals = computed(() => this.rows().map(nutrients).reduce((a, n) => {
    for (const k of Object.keys(a) as (keyof Nutrients)[]) a[k] += n[k];
    return a;
  }, { calories: 0, protein: 0, carbohydrates: 0, fat: 0, fibre: 0 } as Nutrients));
  protected readonly shapes = computed(() => [...this.rows().flatMap(r => r.boxes.map((b, i) => ({ b, color: r.color, tag: i ? '' : r.food.name + (r.count > 1 ? ` × ${r.count}` : '') }))),
    ...this.unnamed().map(u => ({ b: u.finding.boxes[0], color: '#fff', tag: `${u.number}` }))]);

  private file: File | null = null;
  private token: string | null = null;
  private from: Point | null = null;
  private nextId = 0;
  private run = 0; // goes up when the photo changes, so late answers for an old photo are ignored
  private dirty = false;

  /* ---- choosing a photo ---- */
  protected chosen(input: HTMLInputElement) { if (input.files?.[0]) this.preview(input.files[0]); input.value = ''; }
  protected dropped(e: DragEvent) { e.preventDefault(); this.over.set(false); const f = e.dataTransfer?.files[0]; if (f) this.preview(f); }
  @HostListener('window:paste', ['$event']) protected pasted(e: ClipboardEvent) {
    const f = [...(e.clipboardData?.files ?? [])].find(x => x.type.startsWith('image/'));
    if (f && this.step() !== 'result') this.preview(f);
  }
  private preview(f: File) {
    if (!/\.(jpe?g|png)$/i.test(f.name)) return this.ui.toast('Use a JPG, JPEG or PNG photo.', true);
    if (f.size > LIMIT) return this.ui.toast('That photo is over 10 MB. Choose a smaller one.', true);
    this.reset(); this.file = f; this.photo.set(URL.createObjectURL(f)); this.step.set('photo');
  }
  private reset() {
    this.run++; this.stopCamera(); if (this.photo()) URL.revokeObjectURL(this.photo()!);
    this.file = this.token = null; this.dirty = false; this.photo.set(null); this.rows.set([]); this.unnamed.set([]); this.line.set(null); this.draft.set(null); this.tool.set(null); this.showHeat.set(false); this.busy.set(false); this.step.set('start');
  }
  protected async restart() { if (await this.canLeave()) this.reset(); }
  canLeave() { return !this.dirty || this.ui.ask({ title: 'Leave this meal?', text: 'It has not been saved.', action: 'Leave without saving' }); }
  @HostListener('window:beforeunload', ['$event']) protected closing(e: BeforeUnloadEvent) { if (this.dirty) e.preventDefault(); }

  /* ---- camera ---- */
  protected async openCamera() {
    if (!navigator.mediaDevices) return this.ui.toast('The camera needs HTTPS or localhost. Choose a photo instead.', true);
    try { this.stream.set(await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' }, width: { ideal: 1600 } } })); this.step.set('camera'); }
    catch (e) { this.ui.toast((e as Error).name === 'NotAllowedError' ? 'Camera access is blocked. Allow it in your browser, or choose a photo.' : 'No camera was found. Choose a photo instead.', true); }
  }
  protected closeCamera() { this.stopCamera(); this.step.set('start'); }
  private stopCamera() { this.stream()?.getTracks().forEach(t => t.stop()); this.stream.set(null); }
  protected shoot() {
    const v = this.video()?.nativeElement;
    if (!v?.videoWidth) return;
    const c = document.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext('2d')!.drawImage(v, 0, 0);
    c.toBlob(b => { if (b) this.preview(new File([b], 'camera.jpg', { type: 'image/jpeg' })); }, 'image/jpeg', .92);
  }
  ngOnDestroy() { this.stopCamera(); if (this.photo()) URL.revokeObjectURL(this.photo()!); }

  /* ---- analysis ---- */
  private row(f: Omit<Finding, 'confidence' | 'state' | 'proof'> & Partial<Finding>): Row {
    const id = this.nextId++;
    return { ...f, confidence: f.confidence ?? null, id, color: COLORS[id % COLORS.length], original: f.food.food_id };
  }
  protected async analyse() {
    const mine = ++this.run; this.busy.set(true); this.nextId = 0;
    try {
      const r = await this.api.analyse(this.file!);
      if (mine !== this.run) return;
      this.token = r.analysis; this.heatmap.set(r.heatmap); this.rows.set(r.items.map(i => this.row(i))); this.dirty = r.items.length > 0;
      this.unnamed.set(r.unnamed.map((finding, i) => ({ id: i, number: i + 1, finding })));
      const n = r.items.length, doubt = r.items.filter(i => i.state !== 'confident').length;
      this.verdict.set(r.state === 'not_food' ? 'No food was found in this photo. If there is some, box it on the photo or add it by name.'
        : r.state === 'unknown' ? 'The model does not recognise this well. It may be a food it was not trained on. Check the guess below, or choose the right food.'
        : `Found ${n} ${n === 1 ? 'food' : 'foods'}. ` + (r.unnamed.length ? `${r.unnamed.length} more ${r.unnamed.length === 1 ? 'needs' : 'need'} a name from you. ` : '') + (doubt ? `The model is unsure about ${doubt < n ? doubt : n === 1 ? 'it' : 'all of them'}, so check the name.` : 'Check the names and weights before saving.'));
      this.step.set('result');
    } catch (e) { if (mine === this.run) this.ui.fail(e); } finally { if (mine === this.run) this.busy.set(false); }
  }
  protected async startWithoutPhoto() { const f = await this.ui.pickFood(); if (!f) return; this.reset(); this.verdict.set('Set each weight, then save the meal.'); this.step.set('result'); this.add(f); }
  protected async addAnother() { const f = await this.ui.pickFood('Add a food'); if (f) this.add(f); }
  private add(food: Food) { this.rows.update(r => [...r, this.row({ food, alternatives: [], boxes: [], count: 1, weight: food.serving.grams, weight_source: 'assumed' })]); this.dirty = true; }

  /* ---- correcting the result ---- */
  private change(id: number, change: Partial<Row>) { this.rows.update(rs => rs.map(r => r.id === id ? { ...r, ...change } : r)); this.dirty = true; }
  protected setFood(r: Row, food: Food) { this.change(r.id, { food, ...(r.weight_source === 'assumed' ? { weight: food.serving.grams * r.count } : {}) }); }
  protected async choose(r: Row) { const f = await this.ui.pickFood('Change food'); if (f) this.setFood(r, f); }
  protected setWeight(r: Row, weight: number) { this.change(r.id, { weight: weight || 0, weight_source: 'manual' }); }
  protected nameIt(place: Unnamed, food: Food) {
    this.rows.update(rs => [...rs, { ...this.row(place.finding), food, weight: food.serving.grams }]);
    this.dirty = true; this.ignore(place);
  }
  protected async searchFor(place: Unnamed) { const f = await this.ui.pickFood('What is food ' + place.number + '?'); if (f) this.nameIt(place, f); }
  protected ignore(place: Unnamed) { this.unnamed.update(x => x.filter(u => u.id !== place.id)); }
  protected remove(r: Row) { this.rows.update(rs => rs.filter(x => x.id !== r.id)); }
  protected source(r: Row) {
    return r.weight_source === 'assumed' ? `Assumed: ${r.count > 1 ? r.count + ' × ' : ''}${r.food.serving.label}`
      : r.weight_source === 'reference' ? `Estimated from your reference, likely ${r.low} to ${r.high} g` : 'Weight you entered';
  }

  /* ---- drawing on the photo ---- */
  protected toggle(t: 'box' | 'line') { this.tool.set(this.tool() === t ? null : t); if (this.tool() !== 'line') this.line.set(null); }
  private at(e: PointerEvent): Point {
    const b = this.stage()!.nativeElement.getBoundingClientRect(), c = (v: number) => Math.min(1, Math.max(0, v));
    return [c((e.clientX - b.left) / b.width), c((e.clientY - b.top) / b.height)];
  }
  protected down(e: PointerEvent) { if (!this.tool() || !this.token || this.busy()) return; e.preventDefault(); this.stage()!.nativeElement.setPointerCapture(e.pointerId); this.from = this.at(e); }
  protected move(e: PointerEvent) { if (!this.from) return; const p = this.at(e); if (this.tool() === 'line') this.line.set([...this.from, ...p]); else this.draft.set(ordered(this.from, p)); }
  protected cancel() { this.from = null; this.draft.set(null); }
  protected async up(e: PointerEvent) {
    if (!this.from) return;
    const from = this.from, to = this.at(e); this.from = null;
    if (this.tool() === 'line') { this.line.set([...from, ...to]); return; }
    const box = ordered(from, to);
    if (box[2] - box[0] < .04 || box[3] - box[1] < .04) { this.draft.set(null); return this.ui.toast('Draw a bigger box around the food.', true); }
    const mine = this.run; this.busy.set(true);
    try {
      const r = await this.api.region(this.token!, box);
      if (mine !== this.run) return;
      this.rows.update(x => [...x, this.row(r.item)]); this.dirty = true; this.tool.set(null);
      this.ui.toast(r.state === 'not_food' ? 'That area does not look like food. Check the name.' : r.state === 'confident' ? 'Added ' + r.item.food.name : 'Added a guess. Check the name.');
    } catch (x) { if (mine === this.run) this.ui.fail(x); } finally { if (mine === this.run) { this.busy.set(false); this.draft.set(null); } }
  }
  protected async estimate(e: Event) {
    e.preventDefault();
    const seen = this.rows().filter(r => r.proof);
    if (!seen.length) return this.ui.toast('There is no recognised food on the photo to weigh.', true);
    try {
      const r = await this.api.portion({ analysis: this.token, line: this.line(), length_cm: this.length() || 0, items: seen.map(i => ({ proof: i.proof, food_id: i.food.food_id })) });
      seen.forEach((i, n) => this.change(i.id, { ...r.items[n], weight_source: 'reference' }));
      this.tool.set(null); this.line.set(null); this.ui.toast('Weights estimated from your reference');
    } catch (x) { this.ui.fail(x); }
  }

  /* ---- saving ---- */
  protected async save(e: Event) {
    e.preventDefault(); this.saving.set(true);
    try {
      await this.api.saveMeal({ analysis: this.token, type: this.type(), date: this.date(), items: this.rows().map(r => ({ food_id: r.food.food_id, weight: r.weight, weight_source: r.weight_source, proof: r.proof })) });
      this.dirty = false; await this.router.navigateByUrl('/dashboard');
    } catch (x) { this.ui.fail(x); } finally { this.saving.set(false); }
  }
}
