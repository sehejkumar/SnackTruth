import React, { useRef, useEffect, useState } from 'react';
import * as d3 from 'd3';
import * as topojson from 'topojson-client';

const ProviderMapChart = ({ communities, stations }) => {
  const svgRef = useRef(null);
  const [usMap, setUsMap] = useState(null);


  useEffect(() => {
    d3.json('/us-states-10m.json')
      .then(data => {
        setUsMap(data);
      })
      .catch(err => {
        console.error("Error loading map data:", err);
      });
  }, []);


  useEffect(() => {
    if (!usMap || !communities || !stations) {
      return; 
    }


    const width = 975;
    const height = 610;
    const svg = d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height)
      .html("") 
      .attr('viewBox', `0 0 ${width} ${height}`)
      .style('display', 'block');


    const projection = d3.geoAlbersUsa()
      .scale(1300)
      .translate([width / 2, height / 2]);
    
    const pathGenerator = d3.geoPath().projection(projection);

    svg.append('g')
      .selectAll('path')
      .data(topojson.feature(usMap, usMap.objects.states).features)
      .enter()
      .append('path')
        .attr('d', pathGenerator)
        .attr('fill', '#ddd')
        .attr('stroke', '#fff');


    svg.append('g')
      .selectAll('circle.community')
      .data(communities.filter(d => d.longitude && d.latitude)) // Filter out bad data
      .enter()
      .append('circle')
        .attr('class', 'community')
        .attr('transform', d => `translate(${projection([d.longitude, d.latitude])})`)
        .attr('r', 3)
        .attr('fill', 'blue')
        .attr('opacity', 0.6)
      .append('title')
        .text(d => `Community: ${d.name}\nPollution: ${d.pollution_score}`);


    svg.append('g')
      .selectAll('circle.station')
      .data(stations.filter(d => d.longitude && d.latitude))
      .enter()
      .append('circle')
        .attr('class', 'station')
        .attr('transform', d => `translate(${projection([d.longitude, d.latitude])})`)
        .attr('r', 2)
        .attr('fill', 'red')
      .append('title')
        .text(d => `Station: ${d.name}`);


    const legend = svg.append('g')
      .attr('transform', `translate(20, ${height - 60})`); 

    legend.append('circle')
      .attr('cx', 0)
      .attr('cy', 0)
      .attr('r', 5)
      .attr('fill', 'blue')
      .attr('opacity', 0.6);
    
    legend.append('text')
      .attr('x', 10)
      .attr('y', 5)
      .text('Communities')
      .style('font-size', '14px');

    // Legend: Stations
    legend.append('circle')
      .attr('cx', 0)
      .attr('cy', 25)
      .attr('r', 5)
      .attr('fill', 'red');

    legend.append('text')
      .attr('x', 10)
      .attr('y', 30)
      .text('Monitoring Stations')
      .style('font-size', '14px');

  }, [usMap, communities, stations]); 

  return <svg ref={svgRef}></svg>;
};

export default ProviderMapChart;