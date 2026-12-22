"""Offline CPU smoke test for the pinned experiment environment."""
import unittest

import brian2 as b2
from matplotlib.backends.backend_agg import FigureCanvasAgg
import snntorch as snn
import torch
import torchvision
from matplotlib.figure import Figure


class InstallationTest(unittest.TestCase):
    def test_cpu_spike_and_image(self):
        self.assertIsNone(torch.version.cuda)
        neuron = snn.Leaky(beta=0.9)
        spike, _ = neuron(torch.tensor([2.0]), torch.zeros(1))
        self.assertEqual(spike.item(), 1.0)
        image = torchvision.transforms.functional.to_pil_image(torch.zeros(1, 2, 2))
        self.assertEqual(image.size, (2, 2))
        figure = Figure()
        figure.subplots().imshow(image)
        FigureCanvasAgg(figure).draw()

    def test_brian_threshold(self):
        b2.prefs.codegen.target = "numpy"
        group = b2.NeuronGroup(1, "v : 1", threshold="v > 1", reset="v = 0")
        group.v = 2
        spikes = b2.SpikeMonitor(group)
        b2.Network(group, spikes).run(1 * b2.ms)
        self.assertEqual(spikes.num_spikes, 1)


if __name__ == "__main__":
    unittest.main()
