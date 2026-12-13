import React, {useEffect, useRef, useState} from 'react';
import PropTypes from 'prop-types';
import * as d3 from 'd3';

const ACCENT = '#0f766e';
const ACCENT_DARK = '#134e4a';
const BELOW = '#9ca3af';
const BELOW_DARK = '#4b5563';

const fmtPct = d3.format('.1%');
const fmtInt = d3.format(',');

/**
 * SegmentMosaic is a variable-width (Marimekko-style) bar chart drawn with D3.
 *
 * Each column is one category of a segmenting attribute.
 *  - Column WIDTH  = share of all contacted clients in that segment (volume).
 *  - Column HEIGHT = conversion rate of the segment (positive outcomes / contacts).
 *  - Column AREA   = width x height, i.e. proportional to the number of
 *                    conversions the segment produced.
 * A dashed line marks the overall conversion rate; columns above it are
 * coloured with the accent hue, columns below it in neutral grey.
 *
 * Clicking a column selects that segment (clicking it again clears it) and
 * writes the category to the `selected` prop so Dash callbacks can filter
 * other charts.
 */
export default function SegmentMosaic(props) {
    const {id, data, selected, height, attributeLabel, outcomeLabel, setProps} = props;
    const wrapRef = useRef(null);
    const svgRef = useRef(null);
    const [width, setWidth] = useState(600);
    const [tip, setTip] = useState(null);

    // Re-render on container resize so the chart fills the card.
    useEffect(() => {
        if (!wrapRef.current) {
            return undefined;
        }
        const ro = new ResizeObserver(entries => {
            const w = Math.floor(entries[0].contentRect.width);
            if (w > 0) {
                setWidth(w);
            }
        });
        ro.observe(wrapRef.current);
        return () => ro.disconnect();
    }, []);

    useEffect(() => {
        const svg = d3.select(svgRef.current);
        svg.selectAll('*').remove();
        const rows = (data || []).filter(d => d.n > 0);
        if (!rows.length) {
            return;
        }

        const margin = {top: 16, right: 16, bottom: 64, left: 52};
        const innerW = Math.max(width - margin.left - margin.right, 50);
        const innerH = Math.max(height - margin.top - margin.bottom, 50);

        // Sort by rate so the ranking reads left (best) to right (worst).
        const sorted = rows
            .map(d => ({...d, rate: d.positives / d.n}))
            .sort((a, b) => b.rate - a.rate);
        const total = d3.sum(sorted, d => d.n);
        const overall = d3.sum(sorted, d => d.positives) / total;
        let cum = 0;
        sorted.forEach(d => {
            d.x0 = cum / total;
            cum += d.n;
            d.x1 = cum / total;
        });

        const x = d3.scaleLinear().domain([0, 1]).range([0, innerW]);
        const yMax = Math.max(d3.max(sorted, d => d.rate) * 1.1, overall * 1.5, 0.05);
        const y = d3.scaleLinear().domain([0, yMax]).nice().range([innerH, 0]);

        const g = svg
            .attr('width', width)
            .attr('height', height)
            .append('g')
            .attr('transform', `translate(${margin.left},${margin.top})`);

        // Gridlines + y axis
        g.append('g')
            .attr('class', 'grid')
            .call(d3.axisLeft(y).ticks(5).tickSize(-innerW).tickFormat(''))
            .call(s => s.selectAll('line').attr('stroke', '#e5e7eb'))
            .call(s => s.select('.domain').remove());
        g.append('g')
            .call(d3.axisLeft(y).ticks(5).tickFormat(d3.format('.0%')))
            .call(s => s.select('.domain').remove())
            .call(s => s.selectAll('text').attr('fill', '#4b5563').attr('font-size', 11));
        g.append('text')
            .attr('transform', 'rotate(-90)')
            .attr('x', -innerH / 2)
            .attr('y', -40)
            .attr('text-anchor', 'middle')
            .attr('font-size', 11)
            .attr('fill', '#4b5563')
            .text(`${outcomeLabel} rate`);

        // Bottom axis: cumulative share of contacts
        g.append('g')
            .attr('transform', `translate(0,${innerH})`)
            .call(d3.axisBottom(x).ticks(5).tickFormat(d3.format('.0%')))
            .call(s => s.select('.domain').attr('stroke', '#9ca3af'))
            .call(s => s.selectAll('text').attr('fill', '#4b5563').attr('font-size', 11));
        g.append('text')
            .attr('x', innerW / 2)
            .attr('y', innerH + 54)
            .attr('text-anchor', 'middle')
            .attr('font-size', 11)
            .attr('fill', '#4b5563')
            .text(`Cumulative share of contacted clients (column width = segment size) · ${attributeLabel}`);

        const isAbove = d => d.rate >= overall;
        const fill = d => {
            const base = isAbove(d) ? ACCENT : BELOW;
            const dark = isAbove(d) ? ACCENT_DARK : BELOW_DARK;
            if (selected === null || selected === undefined) {
                return base;
            }
            return d.category === selected ? dark : base;
        };
        const opacity = d =>
            selected === null || selected === undefined || d.category === selected ? 1 : 0.35;

        const gap = sorted.length > 1 ? 1 : 0;
        const cols = g
            .selectAll('rect.col')
            .data(sorted, d => d.category)
            .join('rect')
            .attr('class', 'col')
            .attr('x', d => x(d.x0) + gap / 2)
            .attr('width', d => Math.max(x(d.x1) - x(d.x0) - gap, 0.5))
            .attr('y', d => y(d.rate))
            .attr('height', d => innerH - y(d.rate))
            .attr('fill', fill)
            .attr('opacity', opacity)
            .style('cursor', 'pointer');

        cols.on('mousemove', (event, d) => {
            const [mx, my] = d3.pointer(event, wrapRef.current);
            setTip({x: mx, y: my, d, overall});
        })
            .on('mouseleave', () => setTip(null))
            .on('click', (event, d) => {
                if (setProps) {
                    setProps({selected: d.category === selected ? null : d.category});
                }
            });

        // Category labels inside the columns (only when there is room)
        g.selectAll('text.lbl')
            .data(sorted.filter(d => x(d.x1) - x(d.x0) > 14))
            .join('text')
            .attr('class', 'lbl')
            .attr('transform', d => {
                const cx = (x(d.x0) + x(d.x1)) / 2;
                return `translate(${cx + 4},${innerH - 6}) rotate(-90)`;
            })
            .attr('font-size', 11)
            .attr('fill', d => (isAbove(d) ? '#ffffff' : '#111827'))
            .attr('pointer-events', 'none')
            .text(d => {
                const avail = innerH - y(d.rate) - 8;
                const label = String(d.category);
                const maxChars = Math.floor(avail / 6.5);
                if (maxChars < 3) {
                    return '';
                }
                return label.length > maxChars ? label.slice(0, maxChars - 1) + '…' : label;
            });

        // Overall average line
        g.append('line')
            .attr('x1', 0)
            .attr('x2', innerW)
            .attr('y1', y(overall))
            .attr('y2', y(overall))
            .attr('stroke', '#111827')
            .attr('stroke-dasharray', '5,4')
            .attr('stroke-width', 1.2)
            .attr('pointer-events', 'none');
        g.append('text')
            .attr('x', innerW - 4)
            .attr('y', y(overall) - 6)
            .attr('text-anchor', 'end')
            .attr('font-size', 11)
            .attr('fill', '#111827')
            .attr('pointer-events', 'none')
            .text(`All clients: ${fmtPct(overall)}`);
    }, [data, selected, width, height, attributeLabel, outcomeLabel]);

    return (
        <div id={id} ref={wrapRef} style={{position: 'relative', width: '100%'}}>
            <svg ref={svgRef} role="img" aria-label={`${outcomeLabel} rate by ${attributeLabel}`} />
            {tip && (
                <div
                    style={{
                        position: 'absolute',
                        left: Math.min(tip.x + 12, width - 200),
                        top: Math.max(tip.y - 70, 0),
                        background: '#111827',
                        color: '#fff',
                        padding: '6px 9px',
                        borderRadius: 6,
                        fontSize: 12,
                        lineHeight: 1.45,
                        pointerEvents: 'none',
                        whiteSpace: 'nowrap',
                        boxShadow: '0 2px 8px rgba(0,0,0,.2)',
                    }}
                >
                    <strong>{String(tip.d.category)}</strong>
                    <br />
                    {outcomeLabel} rate: {fmtPct(tip.d.rate)} (all: {fmtPct(tip.overall)})
                    <br />
                    Clients contacted: {fmtInt(tip.d.n)} ({fmtPct(tip.d.x1 - tip.d.x0)} of total)
                    <br />
                    {outcomeLabel}: {fmtInt(tip.d.positives)}
                    <br />
                    <em style={{opacity: 0.8}}>Click to filter the other charts</em>
                </div>
            )}
        </div>
    );
}

SegmentMosaic.defaultProps = {
    data: [],
    selected: null,
    height: 380,
    attributeLabel: 'segment',
    outcomeLabel: 'Subscription',
};

SegmentMosaic.propTypes = {
    /**
     * The ID used to identify this component in Dash callbacks.
     */
    id: PropTypes.string,

    /**
     * One record per category: {category, n, positives}.
     * n = number of rows in the category, positives = rows with the positive outcome.
     */
    data: PropTypes.arrayOf(
        PropTypes.shape({
            category: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
            n: PropTypes.number,
            positives: PropTypes.number,
        })
    ),

    /**
     * The currently selected category (set by clicking a column), or null.
     */
    selected: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),

    /**
     * Height of the chart in pixels.
     */
    height: PropTypes.number,

    /**
     * Name of the segmenting attribute, shown in the axis title.
     */
    attributeLabel: PropTypes.string,

    /**
     * Name of the positive outcome, shown in the axis title and tooltip.
     */
    outcomeLabel: PropTypes.string,

    /**
     * Dash-assigned callback that should be called to report property changes
     * to Dash, to make them available for callbacks.
     */
    setProps: PropTypes.func,
};
