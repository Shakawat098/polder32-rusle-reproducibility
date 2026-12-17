// =====================================================================
// 01_soilgrids_0_30cm_export.js   (Google Earth Engine Code Editor)
// SoilGrids 2.0 -> thickness-weighted mean over 0-30 cm (sand, silt, clay, SOC)
// Output: 4-band GeoTIFF (bands in this order: sand, silt, clay, soc)
//   sand/silt/clay in g/kg, soc in dg/kg  (conversion to % is done in Python)
// =====================================================================

// ---------- SETTINGS ----------
// Boundary asset: VERIFY the full asset path in your Assets tab.
var polder = ee.FeatureCollection('projects/vast-silicon-507007-g5/assets/polder32_boundary');
var region = polder.geometry().buffer(1000);      // 1 km buffer so edge pixels are not lost
var SCALE  = 250;                                  // SoilGrids native resolution (m)
var CRS    = 'EPSG:32645';                         // same CRS as the rest of the paper

// ---------- DEPTH WEIGHTING (0-5, 5-15, 15-30 cm -> weights 5, 10, 15 over 30) ----------
function wmean(assetId, prop) {
  var img = ee.Image(assetId);
  var b1 = img.select(prop + '_0-5cm_mean');
  var b2 = img.select(prop + '_5-15cm_mean');
  var b3 = img.select(prop + '_15-30cm_mean');
  return b1.multiply(5).add(b2.multiply(10)).add(b3.multiply(15)).divide(30).rename(prop);
}

var sand = wmean('projects/soilgrids-isric/sand_mean', 'sand');   // g/kg
var silt = wmean('projects/soilgrids-isric/silt_mean', 'silt');   // g/kg
var clay = wmean('projects/soilgrids-isric/clay_mean', 'clay');   // g/kg
var soc  = wmean('projects/soilgrids-isric/soc_mean',  'soc');    // dg/kg

var stack = sand.addBands(silt).addBands(clay).addBands(soc).toFloat();

// ---------- QUICK CHECKS (read the Console) ----------
var stats = stack.reduceRegion({
  reducer: ee.Reducer.minMax().combine(ee.Reducer.mean(), '', true),
  geometry: polder.geometry(), scale: SCALE, maxPixels: 1e9
});
print('Polder stats (sand/silt/clay g/kg, soc dg/kg):', stats);
// Texture sum must be ~1000 g/kg:
var texSum = sand.add(silt).add(clay).rename('tex_sum');
print('Texture sum min/max:', texSum.reduceRegion({
  reducer: ee.Reducer.minMax(), geometry: polder.geometry(), scale: SCALE, maxPixels: 1e9}));

Map.centerObject(polder, 11);
Map.addLayer(clay, {min: 350, max: 450}, 'clay g/kg');
Map.addLayer(soc,  {min: 150, max: 500}, 'soc dg/kg');
Map.addLayer(polder, {color: 'red'}, 'Polder 32', true, 0.4);

// ---------- EXPORT ----------
// unmask(-9999): masked pixels are written as -9999 so Python can gap-fill them explicitly.
Export.image.toDrive({
  image: stack.unmask(-9999),
  description: 'soilgrids_0_30cm_polder32',
  folder: 'Polder32',
  fileNamePrefix: 'soilgrids_0_30cm_polder32',
  region: region,
  scale: SCALE,
  crs: CRS,
  maxPixels: 1e9,
  fileFormat: 'GeoTIFF'
});