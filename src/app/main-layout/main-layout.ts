import { Component } from '@angular/core';
import {RouterOutlet} from "@angular/router";
import {NavBar} from "../components/nav-bar/nav-bar";

@Component({
    imports: [
        NavBar,
        RouterOutlet,
    ],
  selector: 'app-main-layout',
  styleUrl: './main-layout.css',
  templateUrl: './main-layout.html',
})
export class MainLayout {
}
