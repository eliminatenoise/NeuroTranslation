# Finger movement and pressing force

[Open the hand study](https://eliminatenoise.github.io/NeuroTranslation/previews/neurosurge/scene/src/joint/untimed-hand/) · [Simple](SIMPLE.md) · [Technical](TECHNICAL.md) · [Sources](NOTICE.md)

NeuroTranslate 0.1 predicts how finger bends or pressing loads will change over the next 100, 300 or 600 milliseconds. In the browser, choose a time and reveal the later glove reading. The separate force display shows six sensors across 14 people.

To run the compact model, use Python 3.13 and install its packages with `python -m pip install -r requirements.txt`. Run `python forecast.py` for the invented movement example or `python forecast.py --task force` for pressing. The Simple and Technical editions include the input format, individual recording importer, refitting commands, optional Research Edition and held results.
