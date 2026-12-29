import { Routes } from '@angular/router';
import { loggedIn, loggedOut } from './services/api.service';

const title = (t: string) => `${t} | NutriVision`;
export const routes: Routes = [
  { path: '', pathMatch: 'full', title: 'NutriVision: calories from a photo of your plate', canActivate: [loggedOut], loadComponent: () => import('./pages/home/home.component').then(m => m.HomeComponent) },
  { path: 'login', title: title('Log in'), canActivate: [loggedOut], data: { mode: 'login' }, loadComponent: () => import('./pages/account/account.component').then(m => m.AccountComponent) },
  { path: 'register', title: title('Create an account'), canActivate: [loggedOut], data: { mode: 'register' }, loadComponent: () => import('./pages/account/account.component').then(m => m.AccountComponent) },
  { path: 'how-it-works', title: title('How it works'), loadComponent: () => import('./pages/how-it-works/how-it-works.component').then(m => m.HowItWorksComponent) },
  { path: 'dashboard', title: title('Today'), canActivate: [loggedIn], loadComponent: () => import('./pages/dashboard/dashboard.component').then(m => m.DashboardComponent) },
  { path: 'analyse', title: title('Analyse a meal'), canActivate: [loggedIn], canDeactivate: [(c: { canLeave(): boolean | Promise<boolean> }) => c.canLeave()], loadComponent: () => import('./pages/analyse/analyse.component').then(m => m.AnalyseComponent) },
  { path: 'history', title: title('Meal history'), canActivate: [loggedIn], loadComponent: () => import('./pages/history/history.component').then(m => m.HistoryComponent) },
  { path: 'nutrition', title: title('Nutrition'), canActivate: [loggedIn], loadComponent: () => import('./pages/nutrition/nutrition.component').then(m => m.NutritionComponent) },
  { path: 'settings', title: title('Settings'), canActivate: [loggedIn], loadComponent: () => import('./pages/settings/settings.component').then(m => m.SettingsComponent) },
  { path: '**', title: title('Page not found'), loadComponent: () => import('./pages/not-found/not-found.component').then(m => m.NotFoundComponent) },
];
