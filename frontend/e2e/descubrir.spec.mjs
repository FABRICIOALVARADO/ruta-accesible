import { test, expect } from '@playwright/test';

test('los distritos y categorías abren fichas con ubicación', async ({page})=>{
  await page.goto('/');
  await page.getByRole('link',{name:'Descubrir lugares',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Descubre la ciudad',exact:true})).toBeVisible();
  await page.getByRole('link',{name:/DISTRITO.*El Tambo/}).click();
  await expect(page).toHaveURL(/\/distritos\/tambo$/);
  await expect(page.getByRole('heading',{name:'El Tambo',exact:true})).toBeVisible();
  await expect(page.getByRole('heading',{name:'Parque de los Sombreros',exact:true})).toBeVisible();
  await page.getByRole('link',{name:/Parques.*\(/}).click();
  await expect(page.getByLabel('Distrito',{exact:true})).toHaveValue('tambo');
  await expect(page.locator('ra-place-card')).toHaveCount(1);
  await page.getByRole('link',{name:/Ver ficha/}).click();
  await expect(page.getByRole('heading',{name:'Ubicación de Parque de los Sombreros',exact:true})).toBeVisible();
});
