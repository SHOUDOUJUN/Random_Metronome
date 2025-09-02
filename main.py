from metronome import Metronome
from ui import MetronomeUI

def main():
    metronome = Metronome()
    ui = MetronomeUI(metronome)
    ui.run()

if __name__ == "__main__":
    main()