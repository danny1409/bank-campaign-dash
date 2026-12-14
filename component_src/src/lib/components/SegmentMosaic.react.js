import React, {useEffect, useRef, useState} from 'react';
import PropTypes from 'prop-types';
import * as d3 from 'd3';

const TEAL = '#0f766e';
const GREY = '#9ca3af';
const pct = d3.format('.0%');
const pct1 = d3.format('.1%');

/**
 * SegmentMosaic: a variable-width bar chart drawn with D3.
 * One column per segment. Width = share of calls, height = subscription rate,
 * so the area of a column is proportional to the subscriptions it won.
 * Columns above the average are teal, the rest grey. Clicking a column
 * writes its category to `selected` (clicking it again clears it).
 */
export default function SegmentMosaic({id, data, selected, height, attributeLabel, setProps}) {
    const wrapRef = useRef(null);
    const svgRef = useRef(null);
    const [width, setWidth] = useState(600);
    const [tip, setTip] = useState(null);

    // Redraw when the card changes width.
    useEffect(() => {
        const ro = new ResizeObserver(([e]) => setWidth(Math.max(Math.floor(e.contentRect.width), 200)));
        ro.observe(wrapRef.current);
        return () => ro.disconnect();
    }, []);

    useEffect(() => {
        const svg = d3.select(svgRef.current).attr('width', width).attr('height', height);
        svg.selectAll('*').remove();
        const rows = (data || [])
            .filter(d => d.n > 0)
            .map(d => ({...d, rate: d.positives / d.n}))
            .sort((a, b) => b.rate - a.rate);
        if (!rows.length) {
            return;
        }

        const m = {top: 22, right: 12, bottom: 44, left: 48};
        const w = width - m.left - m.right;
        const h = height - m.top - m.bottom;
        const total = d3.sum(rows, d => d.n);
        const avg = d3.sum(rows, d => d.positives) / total;
        let cum = 0;
        rows.forEach(d => {
            d.x0 = cum / total;
            cum += d.n;
            d.x1 = cum / total;
        });

        const x = d3.scaleLinear().domain([0, 1]).range([0, w]);
        const y = d3.scaleLinear().domain([0, d3.max(rows, d => d.rate) * 1.15]).nice().range([h, 0]);
        const g = svg.append('g').attr('transform', `translate(${m.left},${m.top})`);
        const text = (sel, size = 11, color = '#4b5563') => sel.attr('font-size', size).attr('fill', color);

        g.append('g')
            .call(d3.axisLeft(y).ticks(5).tickSize(-w).tickFormat(pct))
            .call(s => s.select('.domain').remove())
            .call(s => s.selectAll('line').attr('stroke', '#e5e7eb'))
            .call(s => text(s.selectAll('text')));
        g.append('text').attr('transform', 'rotate(-90)').attr('x', -h / 2).attr('y', -36)
            .attr('text-anchor', 'middle').call(text).text('Subscribed');
        g.append('g').attr('transform', `translate(0,${h})`)
            .call(d3.axisBottom(x).ticks(5).tickFormat(pct))
            .call(s => text(s.selectAll('text')));
        g.append('text').attr('x', w / 2).attr('y', h + 36).attr('text-anchor', 'middle').call(text)
            .text(`Share of all calls, by ${attributeLabel} (wider column = more calls)`);

        const isSel = d => selected === null || selected === undefined || d.category === selected;
        const colW = d => x(d.x1) - x(d.x0);
        g.selectAll('rect').data(rows).join('rect')
            .attr('x', d => x(d.x0) + 0.5)
            .attr('width', d => Math.max(colW(d) - 1, 0.5))
            .attr('y', d => y(d.rate))
            .attr('height', d => h - y(d.rate))
            .attr('fill', d => (d.rate >= avg ? TEAL : GREY))
            .attr('opacity', d => (isSel(d) ? 1 : 0.3))
            .style('cursor', 'pointer')
            .on('mousemove', (event, d) => {
                const [mx, my] = d3.pointer(event, wrapRef.current);
                setTip({x: mx, y: my, d});
            })
            .on('mouseleave', () => setTip(null))
            .on('click', (event, d) => setProps && setProps({selected: d.category === selected ? null : d.category}));

        // Rate above each column and the name inside it, where they fit.
        const wide = rows.filter(d => colW(d) > 26 && Math.abs(y(d.rate) - y(avg)) > 14);
        g.selectAll('text.rate').data(wide).join('text')
            .attr('x', d => x(d.x0) + colW(d) / 2).attr('y', d => y(d.rate) - 4)
            .attr('text-anchor', 'middle').call(s => text(s, 11, '#111827')).text(d => pct(d.rate));
        g.selectAll('text.name').data(rows.filter(d => colW(d) > 14 && h - y(d.rate) > 40)).join('text')
            .attr('transform', d => `translate(${x(d.x0) + colW(d) / 2 + 4},${h - 6}) rotate(-90)`)
            .attr('pointer-events', 'none')
            .call(s => text(s, 11, '#ffffff'))
            .text(d => String(d.category).slice(0, Math.floor((h - y(d.rate) - 10) / 6.5)));

        g.append('line').attr('x1', 0).attr('x2', w).attr('y1', y(avg)).attr('y2', y(avg))
            .attr('stroke', '#111827').attr('stroke-dasharray', '5,4').attr('pointer-events', 'none');
        g.append('text').attr('x', w).attr('y', y(avg) - 5).attr('text-anchor', 'end')
            .call(s => text(s, 11, '#111827')).text(`Average ${pct1(avg)}`);
    }, [data, selected, width, height, attributeLabel]);

    return (
        <div id={id} ref={wrapRef} style={{position: 'relative', width: '100%'}}>
            <svg ref={svgRef} role="img" aria-label={`Subscription rate by ${attributeLabel}`} />
            {tip && (
                <div style={{position: 'absolute', left: Math.min(tip.x + 12, width - 220), top: Math.max(tip.y - 60, 0),
                    background: '#111827', color: '#fff', padding: '6px 9px', borderRadius: 6, fontSize: 12,
                    lineHeight: 1.45, pointerEvents: 'none', whiteSpace: 'nowrap'}}>
                    <strong>{String(tip.d.category)}</strong><br />
                    {pct1(tip.d.rate)} of {d3.format(',')(tip.d.n)} calls subscribed<br />
                    {pct1(tip.d.x1 - tip.d.x0)} of all calls. Click to filter.
                </div>
            )}
        </div>
    );
}

SegmentMosaic.defaultProps = {data: [], selected: null, height: 380, attributeLabel: 'segment'};

SegmentMosaic.propTypes = {
    /** The ID used to identify this component in Dash callbacks. */
    id: PropTypes.string,
    /** One record per category: {category, n, positives}. */
    data: PropTypes.arrayOf(PropTypes.shape({
        category: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
        n: PropTypes.number,
        positives: PropTypes.number,
    })),
    /** The selected category (set by clicking a column), or null. */
    selected: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
    /** Chart height in pixels. */
    height: PropTypes.number,
    /** Name of the grouping attribute, shown under the x axis. */
    attributeLabel: PropTypes.string,
    /** Set by Dash to report property changes. */
    setProps: PropTypes.func,
};
