import {Component, Input} from '@angular/core';
import {JobResults} from "../../sidecar.models";
import {basename} from "../../utils";

@Component({
  imports: [],
  selector: 'app-scan-results',
  styleUrl: './scan-results.css',
  templateUrl: './scan-results.html',
})
export class ScanResults {

  @Input() scanResults: JobResults | null = null;


  getFileName(filePath: string) {
    try {
      return basename(filePath);
    }catch(err) {
      console.error(err);
      return null;
    }
  }

}
