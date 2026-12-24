import {Component, signal} from '@angular/core';
import {SidecarService} from "../../services/sidecar.service";
import {PurgeResults} from "./settings-view.models";
import {Loader} from "../../components/loader/loader";

@Component({
  imports: [
    Loader
  ],
  selector: 'app-settings-view',
  styleUrl: './settings-view.css',
  templateUrl: './settings-view.html'
})
export class SettingsView {

  private purgeLoading = signal<boolean>(false);

  constructor(private sidecar: SidecarService) {}

  async purgeFaces(){
    try {
      this.purgeLoading.set(true);
      const response = await this.sidecar.call<PurgeResults>("faces.purge", {})
      if(response.status === "success"){
        console.log("Success")
      }else{
        console.error("Failed to purge reuslts");
      }
    } catch (e) {
      console.error(e);
    } finally {
      this.purgeLoading.set(false);
    }
  }
}
