import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { DialogsComponent } from './components/dialogs/dialogs.component';
import { FooterComponent } from './components/footer/footer.component';
import { HeaderComponent } from './components/header/header.component';
import { ToastComponent } from './components/toast/toast.component';
import { Session } from './services/api.service';

/** The frame around every page. */
@Component({
  selector: 'app-root',
  imports: [RouterOutlet, HeaderComponent, FooterComponent, ToastComponent, DialogsComponent],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css',
})
export class AppComponent {
  constructor() { void inject(Session).ready(); }
  protected skip(e: Event) { e.preventDefault(); document.getElementById('main')?.focus(); }
}
