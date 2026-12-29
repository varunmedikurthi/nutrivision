import { Directive, ElementRef, inject, afterNextRender, output } from '@angular/core';

/** Opens a <dialog> as a real modal as soon as it is on the page. */
@Directive({ selector: 'dialog[appModal]', host: { '(cancel)': '$event.preventDefault(); closed.emit()' } })
export class Modal {
  readonly closed = output<void>();
  constructor() {
    const el = inject<ElementRef<HTMLDialogElement>>(ElementRef).nativeElement;
    afterNextRender(() => { el.showModal(); el.querySelector<HTMLElement>('input')?.focus(); });
  }
}
