import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

const PieChart = ({ data }) => {
  const svgRef = useRef(null);

  useEffect(() => {
    if (!data || data.length === 0) {
      return;
    }


    const width = 450;
    const height = 450;
    const margin = 40;

    const radius = Math.min(width, height) / 2 - margin;


    const svg = d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height)
      .html("") 
      .append('g')

        .attr('transform', `translate(${width / 2},${height / 2})`);


    const brandNames = data.map(d => d.name);
    const color = d3.scaleOrdinal()
      .domain(brandNames)
      .range(d3.schemeCategory10); 


    const pie = d3.pie()
      .value(d => d.count) 
      .sort(null); 

    const pieData = pie(data);


    const arc = d3.arc()
      .innerRadius(0) 
      .outerRadius(radius);


    svg.selectAll('path')
      .data(pieData)
      .enter()
      .append('path')
        .attr('d', arc) 
        .attr('fill', d => color(d.data.name))
        .attr('stroke', 'white')
        .style('stroke-width', '2px');

 
    const labelArc = d3.arc()
      .innerRadius(radius * 0.7)
      .outerRadius(radius * 0.7);

    svg.selectAll('text')
      .data(pieData)
      .enter()
      .append('text')
        .attr('transform', d => `translate(${labelArc.centroid(d)})`) 
        .attr('text-anchor', 'middle')
        .style('fill', 'white')
        .style('font-size', '12px')

        .text(d => (d.data.count > 0 ? d.data.count : ''));

  }, [data]);

  return <svg ref={svgRef}></svg>;
};

export default PieChart;