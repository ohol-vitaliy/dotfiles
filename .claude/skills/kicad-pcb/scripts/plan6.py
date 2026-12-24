WIDTHS = {'GND': 0.3, '2032': 0.3, 'Net-(D4-K)': 0.6}
BCOST = 1.3
VIA = 20.0
ORDER = ['Net-(U2-SER)', 'Net-(U2-RCLK)', 'RA0', 'GND', '2032', 'RA1', 'RA2', 'RA3']
LEFT = (0, 30, 10.6, 47.6)
HOLE = (23, 40.5, 30, 50)
BLOCK = {n: [LEFT, HOLE] for n in ['RA0', 'RA1', 'RA2', 'RA3', '2032', 'Net-(U2-SER)', 'Net-(U2-RCLK)']}
