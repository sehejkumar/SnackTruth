import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

const ProviderBubbleChart = ({ data }) => {
  const svgRef = useRef(null);

  useEffect(() => {
    if (!data || data.length === 0) return;

    const width = 600;
    const height = 400;
    const margin = { top: 20, right: 30, bottom: 60, left: 60 }; 


    const svg = d3.select(svgRef.current)
      .attr('width', width + margin.left + margin.right)
      .attr('height', height + margin.top + margin.bottom)
      .html("")
      .append('g')
        .attr('transform', `translate(${margin.left},${margin.top})`);


    const maxIncome = d3.max(data, d => d.median_income);
    const maxPollution = d3.max(data, d => d.pollution_score);
    const maxPopulation = d3.max(data, d => d.population);

    const x = d3.scaleLinear()
      .domain([0, maxIncome])
      .range([0, width]);

    const y = d3.scaleLinear()
      .domain([0, maxPollution])
      .range([height, 0]);

    const r = d3.scaleSqrt() 
      .domain([0, maxPopulation])
      .range([3, 30]); 


    svg.append('g')
      .attr('transform', `translate(0,${height})`)
      .call(d3.axisBottom(x).ticks(5).tickFormat(d3.format("~s"))) 
      .append('text')
        .attr('fill', 'black')
        .attr('x', width / 2)
        .attr('y', margin.bottom - 10)
        .style('text-anchor', 'middle')
        .text('Median Income ($)');

    svg.append('g')
      .call(d3.axisLeft(y))
      .append('text')
        .attr('fill', 'black')
        .attr('transform', 'rotate(-90)')
        .attr('y', -margin.left + 15)
        .attr('x', -height / 2)
        .style('text-anchor', 'middle')
        .text('Pollution Score (1-5)');


    svg.selectAll('circle')
      .data(data)
      .enter()
      .append('circle')
        .attr('cx', d => x(d.median_income))
        .attr('cy', d => y(d.pollution_score))
        .attr('r', d => r(d.population))
        .attr('fill', 'rgba(100, 150, 200, 0.6)')
        .attr('stroke', 'black')
      .append('title')
        .text(d => 
          `${d.name}, ${d.state}\nIncome: $${d.median_income}\nPollution: ${d.pollution_score}\nPopulation: ${d.population}`
        );


    const legendSize = svg.append('g')
      .attr('transform', `translate(${width - 100}, ${height - 80})`);

    const legendSizes = [Math.round(maxPopulation / 5), Math.round(maxPopulation / 2), maxPopulation];

    legendSize.selectAll('circle')
      .data(legendSizes)
      .enter()
      .append('circle')
        .attr('cy', d => -r(d))
        .attr('r', d => r(d))
        .attr('fill', 'none')
        .attr('stroke', 'gray');
    
    legendSize.selectAll('text')
      .data(legendSizes)
      .enter()
      .append('text')
        .attr('y', d => -2 * r(d))
        .attr('dy', '1.3em')
        .text(d => d3.format(".1s")(d)) 
        .style('text-anchor', 'middle')
        .style('font-size', '10px');

    legendSize.append('text')
      .attr('y', 20)
      .text('Population')
      .style('text-anchor', 'middle')
      .style('font-weight', 'bold')
      .style('font-size', '12px');

  }, [data]);

  return <svg ref={svgRef}></svg>;
};

export default ProviderBubbleChart;