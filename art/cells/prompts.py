"""Write the image prompt for each cell sketch: <name>.prompt.txt next to <name>.sketch.png."""
import sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '.')

STYLE = ('Style: a polished biochemistry-textbook illustration with soft 3D shading, like the cut-away cell '
         'drawings in the Lehninger textbook: glossy organelles with gentle highlights and soft shadows, membranes '
         'with visible thickness, seen straight from the front so the cell face stays flat. Colour code as in the '
         'textbook: blue nucleus and endoplasmic reticulum with small red ribosomes, brown-tan mitochondria, green '
         'chloroplasts, pale beige cytoplasm.')

RULES = ('Keep the composition of the attached layout sketch exactly: every structure at the same position, size '
         'and shape, in the same colour family. Large plain areas of cytoplasm and the centres of the big organelles '
         'will later carry text, so keep them plain and light: do NOT add any structures, ribosomes, vesicles, '
         'filaments or decorations that are not in the sketch. Pure white background outside the cell. '
         'Absolutely no text, letters, numbers, labels, arrows or watermark.')

CELLS = {
    'animal': 'A representative ANIMAL cell in cross-section. Plasma membrane (grey outline, a thin lipid bilayer '
              'edge); nucleus (blue, upper left) with double envelope, pores and a darker nucleolus; rough ER (blue '
              'cisternae with red ribosomes) below it; a small Golgi stack; a peroxisome (orange) and a lysosome '
              '(red); ONE very large mitochondrion (lower right) with outer membrane, inner membrane and short '
              'cristae only along its rim, its matrix a plain light area.',
    'hepatocyte': 'A liver cell (hepatocyte), polyhedral in outline. Same organelles as a typical animal cell: '
                  'nucleus, rough ER, Golgi, peroxisome, lysosome, ONE very large mitochondrion (lower right, cristae '
                  'only along its rim, plain matrix), and a small cluster of dark glycogen rosettes in the lower left '
                  'corner only.',
    'myocyte': 'A segment of a SKELETAL MUSCLE fiber, cut at the left and right edges of the image, the sarcolemma '
               'along the top and bottom. A flattened nucleus just under the sarcolemma (top left); sarcoplasmic '
               'reticulum (blue tubules) below it; in the lower left, three striated myofibrils (pink-red, with '
               'regular dark A bands, light I bands and thin Z lines) with small mitochondria between them; ONE '
               'very large mitochondrion (lower right, cristae only along its rim, plain matrix).',
    'adipocyte': 'A WHITE ADIPOCYTE (fat cell). One huge single lipid droplet (glossy pale yellow) fills the left '
                 'part of the cell; the nucleus is pressed flat against the droplet\'s rim (top); a little ER; ONE '
                 'large mitochondrion (lower right, cristae only along its rim, plain matrix).',
    'neuron': 'A NEURON cell body. Branching dendrites leave the cell body at the corners and run out of the image; '
              'the axon leaves on the right, with two myelin sheath segments. Inside the cell body: nucleus with a '
              'prominent nucleolus (upper left), Nissl bodies (rough ER stacks, blue with red ribosomes), a small '
              'Golgi stack, ONE large mitochondrion (lower right, cristae only along its rim, plain matrix).',
    'erythrocyte': 'A single mature human RED BLOOD CELL seen from above: a smooth biconcave disc, red, with the '
                   'paler central dip shaded to show the concave shape. No nucleus and no organelles. The right part '
                   'of the image stays pure white.',
    'plant': 'A representative PLANT cell (leaf mesophyll) in cross-section. A thick tan cell wall around the cell, '
             'the plasma membrane just inside it; a large central vacuole (pale grey-blue, with its tonoplast '
             'membrane) on the left; the nucleus (blue) at the top middle; ONE very large chloroplast (upper right) '
             'with double envelope and grana stacks of thylakoids only along its lower edge, its stroma a plain '
             'light green area; ONE very large mitochondrion (lower right, cristae only along its rim, plain '
             'matrix); a peroxisome (pale orange, bottom middle); two small chloroplasts at the bottom left.',
}

for name, what in CELLS.items():
    text = (f'Use your image generation tool to create ONE image, landscape 1536x1024, and save it as {{OUT}}.png '
            f'in the current directory.\n\n{what}\n\n{STYLE}\n\n{RULES}\n\nWhen the file is saved, reply with just '
            f'the file name.\n')
    (OUT / f'{name}.prompt.txt').write_text(text, encoding='utf-8')
print(' '.join(CELLS))
