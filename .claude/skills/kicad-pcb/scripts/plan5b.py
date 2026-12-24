WIDTHS = {'GND': 0.3, '2032': 0.3, 'Net-(D4-K)': 0.6}
BCOST = 1.6
VIA = 30.0
Q = ['Net-(U2-QB)', 'Net-(U2-QC)', 'Net-(U2-QD)', 'Net-(U2-QE)', 'Net-(U2-QF)', 'Net-(U2-QG)', 'Net-(U2-QH)']
ORDER = Q + ['Net-(D4-K)', 'GND', '2032', 'RA3', 'RA0', 'RA1', 'RA2', 'Net-(U2-SER)', 'Net-(U2-RCLK)', 'Net-(D1-A)']
RESERVE = [(0, 13.8, 12.5, 16.2, 39.7)]
RESERVE_NETS = Q
