import { Routes } from '@angular/router';
import {MainLayout} from "./main-layout/main-layout";
import {HomeView} from "./pages/home-view/home-view";
import {PeopleView} from "./pages/people-view/people-view";
import {SettingsView} from "./pages/settings-view/settings-view";
import {ReviewQueueComponent} from "./pages/review-queue/review-queue.component";


export const routes: Routes = [
    {
        path: '',
        component: MainLayout,
        children: [
                { path: "home", component: HomeView },
                { path: "people", component: PeopleView },
                { path: 'review', component: ReviewQueueComponent },
                { path: 'settings', component: SettingsView },
                { path: '', redirectTo: '/home', pathMatch: 'full' },
                { path: '**', redirectTo: '/home' }
        ]
    },
    { path: '', redirectTo: '/home', pathMatch: 'full' },
    { path: '**', redirectTo: '/home' }
];