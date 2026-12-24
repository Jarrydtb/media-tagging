import {Component, signal} from '@angular/core';
import {NgClass} from "@angular/common";
import {Router, RouterLink, RouterLinkActive} from "@angular/router";

@Component({
    imports: [
        RouterLink,
        RouterLinkActive
    ],
  selector: 'app-nav-bar',
  styleUrl: './nav-bar.css',
  templateUrl: './nav-bar.html',
})
export class NavBar {

  currentPage = signal<string | null>(null);

  navs: NavItem[] = [
      {name: 'Home', link: '/home'},
      {name: 'Review', link: '/review'},
      {name: 'People', link: '/people'},
      {name: 'Settings', link: '/settings'},
  ];

  constructor(private router: Router) {
  }

  ngOnInit() {
    this.currentPage.set(this.router.url)
      console.log(this.currentPage());
  }
}
