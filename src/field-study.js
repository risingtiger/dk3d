/** Use the same catalog for the Blender part hierarchy, word targets, and layer explorer. */
export function fieldStudy(study) {
  const { id, slug, name, scientificName, layers, source, guideText, ...settings } = study;
  const directory = '/models/' + slug;
  return {
    id,
    ...settings,
    catalog: layers,
    layerOrder: layers.map(layer => layer.id),
    model: directory + '/study.glb',
    poster: directory + '/plate.png',
    previews: directory,
    notes: layers.map(layer => layer.note),
    readingLabels: {
      enabled: true,
      layers: Object.fromEntries(layers.map(({ id, cards, parts }) => [
        id, cards.map(part => ({ word: parts[part], targets: [{ part }] })),
      ])),
    },
    guide: `<h2>${name}</h2><em>${scientificName}</em><p>${guideText}</p><p>The inside views use color to help you tell the parts apart.</p><a href="${source[1]}" target="_blank" rel="noreferrer">${source[0]}</a>`,
  };
}
