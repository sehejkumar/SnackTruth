import React, { useState, useEffect } from 'react';
import BarChart from '../components/charts/BarChart';
import DonutChart from '../components/charts/DonutChart'; 
import BubbleChart from '../components/charts/BubbleChart';

const Visualizations = () => {
  const [ingredientData, setIngredientData] = useState([]);
  const [brandData, setBrandData] = useState([]);
  const [macroData, setMacroData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAllData = async () => {
      try {
        setLoading(true);
        const [ingRes, brandRes, macroRes] = await Promise.all([
          fetch('/api/ingredient_counts'),
          fetch('/api/brand_ingredient_counts'),
          fetch('/api/food_macros')
        ]);
        
        const ingData = await ingRes.json();
        const brandData = await brandRes.json();
        const macroData = await macroRes.json();

        setIngredientData(ingData.slice(0, 15));
        setBrandData(brandData);
        setMacroData(macroData);

      } catch (err) {
        console.error("Error fetching visualization data:", err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchAllData();
  }, []);

  if (loading) {
    return <div className="container mx-auto p-8">Loading charts...</div>;
  }

  return (
    <div className="container mx-auto p-8">
      <h1 className="text-3xl font-bold mb-8">SnackTruth Data Visualizations</h1>

      <section className="mb-12 p-4 border rounded-lg shadow-md">
        <h2 className="text-2xl font-semibold mb-4">Top 15 Harmful Ingredients by Food Count</h2>
        <BarChart data={ingredientData} />
      </section>

      <section className="mb-12 p-4 border rounded-lg shadow-md">
        <h2 className="text-2xl font-semibold mb-4">Top 10 Brands by Harmful Ingredient Variety</h2>
        <DonutChart data={brandData} /> {/* <-- USE NEW DONUT CHART */}
      </section>

      <section className="mb-12 p-4 border rounded-lg shadow-md">
        <h2 className="text-2xl font-semibold mb-4">Food Macros (Fat vs. Sugar)</h2>
        <p className="text-sm text-gray-600 mb-2">Bubble size represents sodium content.</p>
        <BubbleChart data={macroData} />
      </section>
    </div>
  );
};

export default Visualizations;