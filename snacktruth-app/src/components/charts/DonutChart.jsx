import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

const DonutChart = ({ data }) => {
  const svgRef = useRef(null);

  useEffect(() => {

    const chartData = data.filter(d => d.name !== "All Other Brands");

    if (!chartData || chartData.length === 0) {
      return;
    }

 
    const width = 450;
    const height = 450;
    const margin = 40;
    const radius = Math.min(width, height) / 2 - margin;
    const legendWidth = 200; 

    
    const svg = d3.select(svgRef.current)
      .attr('width', width + legendWidth) 
      .attr('height', height)
      .html("") 
      .append('g')
        
        .attr('transform', `translate(${width / 2},${height / 2})`);

    
    const brandNames = chartData.map(d => d.name);
    const color = d3.scaleOrdinal()
      .domain(brandNames)
      .range(d3.schemeCategory10); 

    
    const pie = d3.pie()
      .value(d => d.count)
      .sort(null); 

    const pieData = pie(chartData);

    
    const arc = d3.arc()
      .innerRadius(radius * 0.5) 
      .outerRadius(radius);

    
    svg.selectAll('path')
      .data(pieData)
      .enter()
      .append('path')
        .attr('d', arc) 
        .attr('fill', d => color(d.data.name)) 
        .attr('stroke', 'white')
        .style('stroke-width', '2px')
      .append('title') 
        .text(d => `${d.data.name}\nVariety Count: ${d.data.count}`);

    
    const legend = svg.append('g')
      
      .attr('transform', `translate(${radius + margin + 20}, ${-height/2 + margin})`);

    legend.selectAll('rect')
      .data(brandNames)
      .enter()
      .append('rect')
        .attr('y', (d, i) => i * 25) 
        .attr('width', 18)
        .attr('height', 18)
        .style('fill', d => color(d));

    legend.selectAll('text')
      .data(brandNames)
      .enter()
      .append('text')
        .attr('x', 24) 
        .attr('y', (d, i) => i * 25 + 9) 
        .attr('dy', '.35em')
        .style('text-anchor', 'start')
        .style('font-size', '12px')
        .text(d => d); 


    const labelArc = d3.arc()
      .innerRadius(radius * 0.7) 
      .outerRadius(radius * 0.7);

    
    svg.selectAll('text.slice-label')
      .data(pieData)
      .enter()
      .append('text')
        .attr('class', 'slice-label')
        .attr('transform', d => `translate(${labelArc.centroid(d)})`) 
        .attr('text-anchor', 'middle')
        .style('fill', 'white')
        .style('font-weight', 'bold')
        .style('font-size', '12px')
        .text(d => (d.data.count > 0 ? d.data.count : '')); 

  }, [data]);

  return <svg ref={svgRef}></svg>;
};

export default DonutChart;