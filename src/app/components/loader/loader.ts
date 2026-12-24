import {Component, Input} from '@angular/core';

@Component({
  imports: [],
  selector: 'app-loader',
  styleUrl: './loader.css',
  templateUrl: './loader.html',
  host: {
    'class': 'loader',
    '[style.--loader-height]': 'this.height',
    '[style.--loader-width]': 'this.width',
  }
})
export class Loader {
  @Input() height: string = "32px";
  @Input() width: string|null = null;
}
