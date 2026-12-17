import drawsvg as draw


class RoutingDrawer:
    PALETTE = ["#2ca02c", "#9467bd", "#d62728", "#1f77b4", "#e6b800",
               "#ff7f0e", "#17becf", "#8c564b", "#e377c2", "#7f7f7f"]

    def __init__(self, n, m, edges, net_points):
        self.rows = n
        self.cols = m
        self.edges = edges
        self.points = net_points

    # ---------- helpers ----------
    def _node(self, i, j):
        return i * self.cols + j

    def _rc(self, v):
        return divmod(v, self.cols)

    def _prepare(self):
        # Undirected, deduplicated, sorted edges per net
        self.nets = [sorted({tuple(sorted(e)) for e in net}) for net in self.edges]
        # Terminals as node ids
        self.terms = [{self._node(i, j) for i, j in pts} for pts in self.points]

    def _pos(self, k, v):
        """Position of net k in cell v: cell centre + the net's fixed offset."""
        r, c = self._rc(v)
        off = (k - (self.K - 1) / 2) * self.step
        return (self.M + (c + 0.5) * self.S + off,
                self.M + (r + 0.5) * self.S + off)

    # ---------- main ----------
    def draw(self, filename="routing.svg", cell=100, margin=30):
        self.S, self.M = cell, margin
        S, M = self.S, self.M
        self._prepare()

        self.K = max(len(self.nets), 1)
        # Offsets stay inside the cell even with many nets
        self.step = min(0.18 * S, 0.8 * S / self.K)

        W = self.cols * S + 2 * M
        H = self.rows * S + 2 * M
        d = draw.Drawing(W, H, origin="top-left")
        d.append(draw.Rectangle(0, 0, W, H, fill="white"))

        grid = draw.Group(id="grid")
        for r in range(self.rows):
            for c in range(self.cols):
                grid.append(draw.Rectangle(M + c * S, M + r * S, S, S, fill="none",
                                           stroke="#cccccc", stroke_width=1))
        d.append(grid)

        for k, net in enumerate(self.nets):
            color = self.PALETTE[k % len(self.PALETTE)]
            g = draw.Group(id=f"net_{k}")
            for u, v in net:
                x1, y1 = self._pos(k, u)
                x2, y2 = self._pos(k, v)
                g.append(draw.Line(x1, y1, x2, y2, stroke=color, stroke_width=4,
                                   stroke_linecap="round"))
            d.append(g)

        for k, ts in enumerate(self.terms):
            color = self.PALETTE[k % len(self.PALETTE)]
            g = draw.Group(id=f"terms_{k}")
            for v in sorted(ts):
                x, y = self._pos(k, v)
                g.append(draw.Circle(x, y, 9, fill=color))
                g.append(draw.Text(str(k), 11, x, y, text_anchor="middle",
                                   dy="0.35em", fill="white", font_family='Arial Black', font_weight='bold'))
            d.append(g)

        d.save_svg(filename)
        return d