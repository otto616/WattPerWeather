// Landmarks drawn on the diorama: main cities (mini skylines), rivers and the prevailing winds.
// Coordinates are approximate and schematic (lon, lat); they are decoration, not survey data.

export const CITIES = [
  { name: "Barcelona", at: [2.17, 41.39], size: 3 },
  { name: "Girona", at: [2.82, 41.98], size: 1.4 },
  { name: "Lleida", at: [0.62, 41.62], size: 1.4 },
  { name: "Tarragona", at: [1.25, 41.12], size: 1.4 },
  { name: "Tortosa", at: [0.52, 40.81], size: 1 },
  { name: "Manresa", at: [1.83, 41.73], size: 1 },
  { name: "Vic", at: [2.25, 41.93], size: 0.9 },
  { name: "Reus", at: [1.11, 41.15], size: 1 },
  { name: "Figueres", at: [2.96, 42.27], size: 0.9 },
  { name: "La Seu d'Urgell", at: [1.46, 42.36], size: 0.8 },
  { name: "Vielha", at: [0.8, 42.7], size: 0.7 },
  { name: "Puigcerdà", at: [1.93, 42.43], size: 0.7 },
];

export const RIVERS = [
  { name: "Ebre", flow: 3, pts: [[0.3, 41.4], [0.4, 41.22], [0.58, 41.14], [0.6, 41.0], [0.52, 40.83], [0.7, 40.76], [0.88, 40.72]] },
  { name: "Segre", flow: 2, pts: [[1.95, 42.4], [1.6, 42.38], [1.46, 42.33], [1.25, 42.2], [1.19, 41.93], [0.81, 41.79], [0.62, 41.62], [0.5, 41.5], [0.3, 41.38]] },
  { name: "Noguera Pallaresa", flow: 1.5, pts: [[1.12, 42.65], [1.13, 42.41], [0.9, 42.17], [0.9, 41.9], [0.81, 41.79]] },
  { name: "Ter", flow: 1.5, pts: [[2.3, 42.4], [2.2, 42.2], [2.28, 42.0], [2.55, 41.96], [2.82, 41.98], [3.1, 42.05], [3.2, 42.04]] },
  { name: "Llobregat", flow: 1.5, pts: [[1.8, 42.2], [1.85, 42.0], [1.83, 41.73], [1.93, 41.47], [2.1, 41.35], [2.17, 41.29]] },
  { name: "Garona", flow: 1, pts: [[0.8, 42.65], [0.7, 42.83], [0.65, 42.88]] },
];

// Wind runs from the north-north-west (tramuntana / mestral): direction of travel in plane coordinates.
export const WIND = { dx: 0.38, dy: 0.92 };
