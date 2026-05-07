import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

const ProviderBarChart = ({ data }) => {
  const svgRef = useRef(null); 

  useEffect(() => {
    if (!data || data.length === 0) return;


    const width = 500;
    const height = 400;
    const margin = { top: 20, right: 30, bottom: 60, left: 150 }; 


    const svg = d3.select(svgRef.current)
      .attr('width', width + margin.left + margin.right)
      .attr('height', height + margin.top + margin.bottom)
      .html("") 
      .append('g')
        .attr('transform', `translate(${margin.left},${margin.top})`);


    const x = d3.scaleLinear()
      .domain([0, d3.max(data, d => d.measurement_mean)])
      .range([0, width]);

    const y = d3.scaleBand()
      .domain(data.map(d => d.name))
      .range([0, height])
      .padding(0.1);


    svg.selectAll('.bar')
      .data(data)
      .enter()
      .append('rect')
        .attr('class', 'bar')
        .attr('x', 0)
        .attr('y', d => y(d.name))
        .attr('height', y.bandwidth())
        .attr('fill', 'green')
        .attr('width', 0) 
      .transition()
      .duration(800)
      .attr('width', d => x(d.measurement_mean));


    svg.selectAll('rect')
      .append('title')
        .text(d => `${d.name}\nMean: ${d.measurement_mean.toFixed(2)} ${d.measurement_unit}`);


    const xAxis = svg.append('g')
      .attr('transform', `translate(0,${height})`)
      .call(d3.axisBottom(x));

    svg.append('g')
      .call(d3.axisLeft(y));

    xAxis.append('text')
      .attr('class', 'axis-label')
      .attr('x', width / 2)
      .attr('y', margin.bottom - 10) 
      .attr('fill', 'black')
      .style('text-anchor', 'middle')
      .text(d => `Measurement Mean (${data[0]?.measurement_unit || ''})`); 

  }, [data]); 

  return <svg ref={svgRef}></svg>;
};

export default ProviderBarChart;