import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

const BubbleChart = ({ data }) => {
  const svgRef = useRef(null);

  useEffect(() => {
    if (!data || data.length === 0) {
      return;
    }

    
    const width = 600;
    const chartBodyHeight = 400; 

    const legendColumnWidth = 250;
    const numColumns = 2;
    
    const margin = { top: 20, right: 500, bottom: 50, left: 60 }; 

    
    const categories = [...new Set(data.map(d => d.category))];
    const legendItemHeight = 20;
    
    
    const itemsPerCol = Math.ceil(categories.length / numColumns);
    
    const legendHeight = itemsPerCol * legendItemHeight + margin.top;
    const chartHeight = chartBodyHeight + margin.top + margin.bottom;

    
    const totalSvgHeight = Math.max(chartHeight, legendHeight);

    
    const svg = d3.select(svgRef.current)
      .attr('width', width + margin.left + margin.right) 
      .attr('height', totalSvgHeight) 
      .html("") 
      .append('g')
        .attr('transform', `translate(${margin.left},${margin.top})`);

    
    const x = d3.scaleLinear()
      .domain([0, d3.max(data, d => d.sugar)])
      .range([0, width]);

    const y = d3.scaleLinear()
      .domain([0, d3.max(data, d => d.fat)])
      .range([chartBodyHeight, 0]); 

    const r = d3.scaleLinear()
      .domain([0, d3.max(data, d => d.sodium)])
      .range([3, 20]); 

    const color = d3.scaleOrdinal()
      .domain(categories)
      .range(d3.schemeCategory10);

    
    svg.append('g')
      .attr('transform', `translate(0,${chartBodyHeight})`) 
      .call(d3.axisBottom(x))
      .append('text') 
        .attr('fill', 'black')
        .attr('x', width / 2)
        .attr('y', margin.bottom - 10)
        .attr('text-anchor', 'middle')
        .text('Sugar (g)');

    svg.append('g')
      .call(d3.axisLeft(y))
      .append('text') 
        .attr('fill', 'black')
        .attr('transform', 'rotate(-90)')
        .attr('y', -margin.left + 15)
        .attr('x', -chartBodyHeight / 2)
        .attr('text-anchor', 'middle')
        .text('Fat (g)');

    
    svg.selectAll('circle')
      .data(data)
      .enter()
      .append('circle')
        .attr('cx', d => x(d.sugar))
        .attr('cy', d => y(d.fat))
        .attr('r', d => r(d.sodium))
        .attr('fill', d => color(d.category))
        .attr('opacity', 0.7)
        .attr('stroke', 'black')
        .attr('stroke-width', 0.5)
      .append('title')
        .text(d => 
          `${d.name}\nCategory: ${d.category}\nSugar: ${d.sugar}g\nFat: ${d.fat}g\nSodium: ${d.sodium}mg`
        );

  
    const legend = svg.selectAll('.legend')
      .data(categories)
      .enter()
      .append('g')
        .attr('class', 'legend')
      
        .attr('transform', (d, i) => {
          const col = Math.floor(i / itemsPerCol); 
          const row = i % itemsPerCol;            
          const xPos = width + 20 + (col * legendColumnWidth); 
          const yPos = row * legendItemHeight;
          return `translate(${xPos}, ${yPos})`;
        }); 

    legend.append('rect')
      .attr('x', 0)
      .attr('width', 18)
      .attr('height', 18)
      .style('fill', d => color(d));

    legend.append('text')
      .attr('x', 24) 
      .attr('y', 9)
      .attr('dy', '.35em')
      .style('text-anchor', 'start')
      .style('font-size', '12px')
      .text(d => d); 

  }, [data]);

  return <svg ref={svgRef}></svg>;
};

export default BubbleChart;