var polder32_box = ee.FeatureCollection(
  'projects/modern-shape-507214-b5/assets/polder32_boundary'
);

Map.centerObject(polder32_box, 12);
Map.addLayer(polder32_box, { color: 'red' }, 'Polder 32 Bounding Box');

var chirps = ee
  .ImageCollection('UCSB-CHG/CHIRPS/DAILY')
  .filterBounds(polder32_box)
  .filterDate('2015-01-01', '2026-01-01')
  .select('precipitation');

var dailyRainfall = chirps.map(function (image) {
  var stats = image.reduceRegion({
    reducer: ee.Reducer.mean(),
    geometry: polder32_box.geometry(),
    scale: 5566,
    maxPixels: 1e9,
  });
  return ee.Feature(null, {
    date: image.date().format('YYYY-MM-dd'),
    year: image.date().get('year'),
    month: image.date().get('month'),
    precipitation_mm: stats.get('precipitation'),
  });
});

Export.table.toDrive({
  collection: dailyRainfall,
  description: 'polder32_chirps_daily_rainfall_2015_2025',
  folder: 'GEE_Exports',
  fileNamePrefix: 'polder32_chirps_daily_2015_2025',
  fileFormat: 'CSV',
});
