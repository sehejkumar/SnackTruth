import React, { useState, useEffect } from 'react';

import ProviderBarChart from '../components/charts/ProviderBarChart';
import ProviderBubbleChart from '../components/charts/ProviderBubbleChart';
import ProviderMapChart from '../components/charts/ProviderMapChart';


const API_BASE = 'https://backend.greensight.me/api';

const fetchAllPages = async (endpoint) => {
  let allData = [];
  let page = 1;
  let totalPages = 1;

  while (page <= totalPages) {
    try {

      const url = `${API_BASE}${endpoint.startsWith('/') ? '' : '/'}${endpoint}?page=${page}&limit=50`;
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`Failed to fetch ${endpoint} page ${page}`);
      }
      const pageData = await response.json();
      allData = allData.concat(pageData.data);
      totalPages = pageData.pages; 
      page++;
    } catch (err) {
      console.error(err);
      break; 
    }
  }
  return allData;
};


const ProviderVisualizations = () => {
  const [pollutantData, setPollutantData] = useState([]);
  const [communityData, setCommunityData] = useState([]);
  const [stationData, setStationData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAllData = async () => {
      try {
        setLoading(true);
       
        const [pollutants, communities, stations] = await Promise.all([
          
          fetch(`${API_BASE}/pollutant?sort=measurement_mean&order=desc&limit=15`).then(res => res.json()),
          
         
          fetchAllPages('/community'),
          
          
          fetchAllPages('/monitoringstation') 
        ]);

        setPollutantData(pollutants.data);
        setCommunityData(communities);
        
        
        setStationData(stations);

      } catch (err) {
        console.error("Error fetching provider data:", err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchAllData();
  }, []);

  if (loading) {
    return <div className="container mx-auto p-8">Loading GreenSight Visualizations...</div>;
  }

  return (
    <div className="container mx-auto p-8">
      <h1 className="text-3xl font-bold mb-8">GreenSight Provider Visualizations</h1>

      <section className="mb-12 p-4 border rounded-lg shadow-md">
        <h2 className="text-2xl font-semibold mb-4">Top 15 Most Prevalent Pollutants</h2>
        <ProviderBarChart data={pollutantData} />
      </section>

      <section className="mb-12 p-4 border rounded-lg shadow-md">
        <h2 className="text-2xl font-semibold mb-4">Community Pollution vs. Median Income</h2>
        <p className="text-sm text-gray-600 mb-2">Bubble size represents population.</p>
        <ProviderBubbleChart data={communityData} />
      </section>

      <section className="mb-12 p-4 border rounded-lg shadow-md">
        <h2 className="text-2xl font-semibold mb-4">Map of Communities and Monitoring Stations</h2>
        <ProviderMapChart communities={communityData} stations={stationData} />
      </section>
    </div>
  );
};

export default ProviderVisualizations;