import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Api, errorText } from '../core/api';
import type { Config, Place } from '../core/models';
import { PlaceCard } from '../shared/place-card';

@Component({imports:[RouterLink,PlaceCard],templateUrl:'./discover.html'})
export class Discover {
  readonly config=signal<Config|null>(null);
  readonly places=signal<Place[]>([]);
  readonly district=signal('');
  readonly loading=signal(true);
  readonly error=signal('');
  readonly districtInfo=computed(()=>this.config()?.catalogs.districts.find(item=>item.id===this.district()));
  readonly selected=computed(()=>this.district() ? this.places().filter(place=>place.district_id===this.district()) : this.places());
  readonly title=computed(()=>this.districtInfo()?.name ?? (this.district() ? 'Distrito no disponible' : 'Descubre la ciudad'));

  constructor() {
    inject(ActivatedRoute).paramMap.pipe(takeUntilDestroyed(inject(DestroyRef))).subscribe(params=>this.district.set(params.get('district') ?? ''));
    const api=inject(Api);
    Promise.all([api.config(),api.places()]).then(([config,places])=>{
      this.config.set(config); this.places.set(places);
    }).catch(error=>this.error.set(errorText(error))).finally(()=>this.loading.set(false));
  }

  count(district:string) { return this.places().filter(place=>place.district_id===district).length; }
  categoryCount(category:string) { return this.selected().filter(place=>place.category_id===category).length; }
}
