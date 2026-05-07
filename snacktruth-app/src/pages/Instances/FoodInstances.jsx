import React, { useEffect, useState, useRef } from "react";
import { getFoodDetail } from '../../services/food';
import InstancePageLayout from '../../components/InstancePageLayout';
import { useParams } from "react-router-dom";
import RelatedLinks from "../../components/RelatedLinks";

// --- Helper: Get Color for NOVA Score ---
const getNovaColor = (score) => {
    if (!score) return "bg-gray-100 text-gray-500 border-gray-200";
    if (score === 1) return "bg-green-100 text-green-700 border-green-200";
    if (score === 2) return "bg-yellow-100 text-yellow-700 border-yellow-200";
    if (score === 3) return "bg-orange-100 text-orange-700 border-orange-200";
    if (score === 4) return "bg-red-100 text-red-700 border-red-200";
    return "bg-gray-100 text-gray-500 border-gray-200";
};

// --- Helper: Get Color for Nutri-Score ---
const getNutriColor = (grade) => {
    if (!grade || grade === 'unknown') return "bg-gray-100 text-gray-500 border-gray-200";
    const g = grade.toLowerCase();
    if (g === 'a') return "bg-green-100 text-green-700 border-green-200";
    if (g === 'b') return "bg-teal-100 text-teal-700 border-teal-200";
    if (g === 'c') return "bg-yellow-100 text-yellow-700 border-yellow-200";
    if (g === 'd') return "bg-orange-100 text-orange-700 border-orange-200";
    if (g === 'e') return "bg-red-100 text-red-700 border-red-200";
    return "bg-gray-100 text-gray-500 border-gray-200";
};

// Helper for Traffic Light scores
const getTrafficLightStyle = (level) => {
    if (level === 'high') return 'bg-red-50 text-red-700 border-red-100';
    if (level === 'moderate') return 'bg-yellow-50 text-yellow-700 border-yellow-100';
    if (level === 'low') return 'bg-green-50 text-green-700 border-green-100';
    return 'bg-gray-50 text-gray-600 border-gray-200';
};

// Helper component for individual nutrient stats
const NutrientStat = ({ label, value, unit = '' }) => {
    const isNumeric = val => val !== null && val !== undefined && typeof val === 'number';
    const displayValue = isNumeric(value) ? `${value}${unit}` : '-';
    
    return (
        <div className="flex flex-col items-center p-3 border border-gray-100 rounded-lg bg-gray-50">
            <span className="text-[10px] text-gray-500 font-bold uppercase tracking-wider mb-1">{label}</span>
            <span className={`text-lg font-bold ${displayValue === '-' ? 'text-gray-300' : 'text-gray-800'}`}>
                {displayValue}
            </span>
        </div>
    );
};

// --- Info Popup Component ---
const InfoPopup = ({ title, content, isOpen, toggle }) => {
    const popupRef = useRef(null);

    // Close on click outside
    useEffect(() => {
        const handleClickOutside = (event) => {
            if (popupRef.current && !popupRef.current.contains(event.target)) {
                if (isOpen) toggle();
            }
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, [isOpen, toggle]);

    return (
        <div className="relative inline-block ml-2 align-top" ref={popupRef}>
            <button 
                onClick={(e) => { e.preventDefault(); toggle(); }}
                className="flex items-center justify-center w-5 h-5 rounded-full bg-gray-100 text-gray-500 hover:bg-blue-100 hover:text-blue-600 transition"
                title="What is this?"
            >
                <span className="text-xs font-serif font-bold italic">i</span>
            </button>
            
            {isOpen && (
                <div className="absolute right-0 top-full mt-2 w-64 bg-white p-4 rounded-xl shadow-xl border border-gray-100 z-50 text-left animate-fade-in-up">
                    <h4 className="text-sm font-bold text-gray-900 mb-2 border-b border-gray-100 pb-2">{title}</h4>
                    <p className="text-xs text-gray-600 leading-relaxed">{content}</p>
                </div>
            )}
        </div>
    );
};

const FoodInstances = () => {
    const { id } = useParams();
    const [currFood, setCurrFood] = useState(null);
    
    // State for info popups
    const [showNovaInfo, setShowNovaInfo] = useState(false);
    const [showNutriInfo, setShowNutriInfo] = useState(false);

    useEffect(() => {
        let cancelled = false;
        async function load() {
            const data = await getFoodDetail(id);
            if (!cancelled) {
                setCurrFood(data);
            }
        }
        load();
        return () => { cancelled = true };
    }, [id]);

    if (!currFood) {
        return (
            <InstancePageLayout>
                <div className="flex items-center justify-center min-h-[50vh]">
                    <div className="text-gray-400 animate-pulse font-medium">Loading details...</div>
                </div>
            </InstancePageLayout>
        );
    }

    // --- Logic for Related Items ---
    let currRelatedIngredients = [];
    if (Array.isArray(currFood.harmful_ingredients)) {
        currRelatedIngredients = currFood.harmful_ingredients
            .map(item => (item && typeof item === 'object' && item.id != null) ? { id: item.id, name: item.name, media: item.media || {} } : null)
            .filter(Boolean);
    }
    if (currRelatedIngredients.length === 0 && Array.isArray(currFood.ingredient_list)) {
        currRelatedIngredients = currFood.ingredient_list.filter(it => it && it.id != null).slice(0, 12);
    }

    let currRelatedBrands = [];
    if (Array.isArray(currFood.brands) && currFood.brands.length > 0) {
        currRelatedBrands = currFood.brands.filter(b => b && b.id != null).map(b => ({ id: b.id, name: b.name, media: b.media || {} }));
    } else if (currFood.brand && currFood.brand.id != null) {
        currRelatedBrands = [currFood.brand];
    }

    // --- Wikipedia & YouTube Logic ---
    const getWikipediaUrl = (name) => `https://en.wikipedia.org/wiki/${encodeURIComponent(name.replace(/ /g, '_'))}`;
    const youtubeVideoId = currFood.youtube_video_id || currFood.youtubeVideoId || null;
    const youtubeWatchUrl = youtubeVideoId ? `https://www.youtube.com/watch?v=${youtubeVideoId}` : `https://www.youtube.com/results?search_query=what+is+${encodeURIComponent(currFood.name)}`;
    const youtubeEmbedUrl = youtubeVideoId ? `https://www.youtube.com/embed/${youtubeVideoId}` : null;

    // --- Data Extraction ---
    const nv = currFood.nutritional_value || {};
    const scores = currFood.scores || {};
    const serving = currFood.serving_size || {};
    const levels = scores.nutrient_levels || {};

    const hasHarmful = currRelatedIngredients.length > 0;

    return (
        <InstancePageLayout>
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                
                {/* --- 1. Top Header Section --- */}
                <div className="mb-8 border-b border-gray-200 pb-8">
                    <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-6">
                        <div className="flex-1">
                            {/* Category Badge */}
                            {currFood.category && (
                                <span className="inline-block px-3 py-1 mb-3 text-xs font-semibold tracking-wide text-blue-800 uppercase bg-blue-50 rounded-full border border-blue-100">
                                    {currFood.category.split(',')[0]}
                                </span>
                            )}
                            <h1 className="text-3xl md:text-5xl font-extrabold text-gray-900 leading-tight mb-2">
                                {currFood.name}
                            </h1>
                            {currFood.upc && <p className="text-sm text-gray-400 font-mono tracking-wide">UPC: {currFood.upc}</p>}
                        </div>
                        
                        {/* Score Badges with Popups */}
                        <div className="flex gap-4 flex-shrink-0">
                            {/* NOVA Badge */}
                            <div className="relative group">
                                <div className={`flex flex-col items-center justify-center w-24 h-24 rounded-2xl border-2 ${getNovaColor(scores.nova_group)} transition-transform transform group-hover:scale-105`}>
                                    <span className="text-[10px] font-bold uppercase opacity-60 mb-1">NOVA</span>
                                    <span className="text-4xl font-extrabold leading-none">{scores.nova_group || "-"}</span>
                                </div>
                                <div className="absolute top-0 right-0 p-1">
                                    <InfoPopup 
                                        title="NOVA Classification"
                                        content="Classifies food by the extent and purpose of industrial processing. Group 1 is unprocessed, while Group 4 is ultra-processed."
                                        isOpen={showNovaInfo}
                                        toggle={() => setShowNovaInfo(!showNovaInfo)}
                                    />
                                </div>
                            </div>

                             {/* Nutri-Score Badge */}
                             <div className="relative group">
                                <div className={`flex flex-col items-center justify-center w-24 h-24 rounded-2xl border-2 ${getNutriColor(scores.nutriscore_grade)} transition-transform transform group-hover:scale-105`}>
                                    <span className="text-[10px] font-bold uppercase opacity-60 mb-1">NUTRI</span>
                                    <span className="text-4xl font-extrabold leading-none uppercase">{scores.nutriscore_grade || "-"}</span>
                                </div>
                                <div className="absolute top-0 right-0 p-1">
                                    <InfoPopup 
                                        title="Nutri-Score"
                                        content="A 5-color nutrition label (A to E) reflecting nutritional value. Green (A) represents the highest nutritional quality."
                                        isOpen={showNutriInfo}
                                        toggle={() => setShowNutriInfo(!showNutriInfo)}
                                    />
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* --- Harmful Warning Banner --- */}
                    {hasHarmful && (
                        <div className="mt-6 p-4 bg-red-50 border border-red-100 rounded-xl justify-center flex items-start gap-4 animate-fade-in-down">
                            
                            <div className="pt-1">
                                <h3 className="text-sm font-bold text-red-900 uppercase tracking-wide">Caution: Harmful Ingredients</h3>
                                <p className="text-sm text-red-800 mt-1 leading-relaxed">
                                    This product contains flagged ingredients: 
                                    <span className="font-semibold bg-red-100 px-1 rounded mx-1">
                                        {currRelatedIngredients.map(i => i.name).join(", ")}
                                    </span>
                                </p>
                            </div>
                        </div>
                    )}
                </div>

                <div className="grid lg:grid-cols-3 gap-8">
                    
                    {/* --- LEFT COLUMN (Main Content) --- */}
                    <div className="lg:col-span-2 space-y-8">
                        
                         {/* Ingredients Text */}
                         <section>
                            <div className="flex items-center gap-2 mb-4">
                                <div className="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center text-green-600">
                                    <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11a1 1 0 10-2 0v2H7a1 1 0 100 2h2v2a1 1 0 102 0v-2h2a1 1 0 100-2h-2V7z" clipRule="evenodd" />
                                    </svg>
                                </div>
                                <h2 className="text-xl font-bold text-gray-800">Ingredients List</h2>
                            </div>
                            <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm">
                                <p className="text-gray-700 leading-7 text-sm">
                                    {currFood.ingredients_text 
                                        ? currFood.ingredients_text 
                                        : <span className="text-gray-400 italic">No ingredient text available.</span>}
                                </p>
                            </div>
                        </section>

                        {/* Nutrition Section */}
                        <section>
                            <div className="flex items-end justify-between mb-4">
                                <div className="flex items-center gap-2">
                                    <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600">
                                        <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                                            <path d="M2 11a1 1 0 011-1h2a1 1 0 011 1v5a1 1 0 01-1 1H3a1 1 0 01-1-1v-5zM8 7a1 1 0 011-1h2a1 1 0 011 1v9a1 1 0 01-1 1H9a1 1 0 01-1-1V7zM14 4a1 1 0 011-1h2a1 1 0 011 1v12a1 1 0 01-1 1h-2a1 1 0 01-1-1V4z" />
                                        </svg>
                                    </div>
                                    <h2 className="text-xl font-bold text-gray-800">Nutritional Facts</h2>
                                </div>
                                <span className="text-xs font-medium text-gray-500 bg-gray-100 px-3 py-1 rounded-full border border-gray-200">
                                    Per {serving.text || 'serving'}
                                </span>
                            </div>

                            <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm">
                                {/* Nutrient Levels */}
                                {Object.keys(levels).length > 0 && (
                                    <div className="flex flex-wrap gap-2 mb-6 pb-6 border-b border-gray-100">
                                        {Object.entries(levels).map(([name, level]) => (
                                            <span key={name} className={`text-[10px] font-bold uppercase px-3 py-1.5 rounded-lg border tracking-wide ${getTrafficLightStyle(level)}`}>
                                                {name.replace(/-/g, ' ')}: {level}
                                            </span>
                                        ))}
                                    </div>
                                )}

                                {/* Main Stats Grid */}
                                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                                    <NutrientStat label="Calories" value={nv.energy_kcal} />
                                    <NutrientStat label="Fat" value={nv.fat_g} unit="g" />
                                    <NutrientStat label="Sat. Fat" value={nv.saturated_fat_g} unit="g" />
                                    <NutrientStat label="Carbs" value={nv.carbohydrates_g} unit="g" />
                                    <NutrientStat label="Sugars" value={nv.sugars_g} unit="g" />
                                    <NutrientStat label="Fiber" value={nv.fiber_g} unit="g" />
                                    <NutrientStat label="Protein" value={nv.proteins_g} unit="g" />
                                    <NutrientStat label="Sodium" value={nv.sodium_mg} unit="mg" />
                                </div>
                            </div>
                        </section>

                        {/* Video Section (Moved to Left Column) */}
                        <section>
                            <div className="flex items-center gap-2 mb-4">
                                <div className="w-8 h-8 rounded-full bg-red-100 flex items-center justify-center text-red-600">
                                    <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                                        <path d="M2 6a2 2 0 012-2h6a2 2 0 012 2v8a2 2 0 01-2 2H4a2 2 0 01-2-2V6zM14.553 7.106A1 1 0 0014 8v4a1 1 0 00.553.894l2 1A1 1 0 0018 13V7a1 1 0 00-1.447-.894l-2 1z" />
                                    </svg>
                                </div>
                                <h2 className="text-xl font-bold text-gray-800">Related Video</h2>
                            </div>
                            
                            <div className="bg-white p-2 rounded-2xl border border-gray-200 shadow-sm overflow-hidden">
                                {youtubeEmbedUrl ? (
                                    <div className="aspect-video w-full rounded-xl overflow-hidden bg-black">
                                        <iframe
                                            src={youtubeEmbedUrl}
                                            title="YouTube video"
                                            className="w-full h-full"
                                            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                                            allowFullScreen
                                        ></iframe>
                                    </div>
                                ) : (
                                    <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                                        <div className="inline-block p-3 bg-gray-100 rounded-full mb-3 text-gray-400">
                                            <svg xmlns="http://www.w3.org/2000/svg" className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                                            </svg>
                                        </div>
                                        <p className="text-sm text-gray-500 font-medium mb-1">No video preview available</p>
                                        <a href={youtubeWatchUrl} target="_blank" rel="noopener noreferrer" className="text-red-600 text-xs font-bold hover:underline">
                                            Try searching on YouTube &rarr;
                                        </a>
                                    </div>
                                )}
                            </div>
                        </section>
                    </div>

                    {/* --- RIGHT COLUMN (Sidebar) --- */}
                    <div className="space-y-6 lg:sticky lg:top-6 h-fit">
                        
                        {/* Main Image Card */}
                        <div className="bg-white p-4 rounded-2xl border border-gray-200 shadow-sm">
                            <div className="aspect-square w-full bg-gray-50 rounded-xl overflow-hidden flex items-center justify-center p-4">
                                <img 
                                    src={currFood.media?.photo || '/logo.jpg'} 
                                    alt={currFood.name} 
                                    className="max-w-full max-h-full object-contain"
                                />
                            </div>
                        </div>

                        {/* Wiki / Reference */}
                        <div className="bg-white p-5 rounded-2xl border border-gray-200 shadow-sm">
                             <h3 className="text-xs font-bold text-gray-500 mb-4 uppercase tracking-wider text-center">Reference</h3>
                             <a 
                                href={getWikipediaUrl(currFood.name)}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="flex items-center justify-between p-3 rounded-xl bg-gray-50 hover:bg-gray-100 hover:border-blue-200 transition border border-gray-100 group"
                            >
                                <span className="text-sm font-bold text-gray-700 group-hover:text-blue-700 transition">
                                    📖 Wikipedia Article
                                </span>
                                <span className="text-gray-400 group-hover:translate-x-1 transition">&rarr;</span>
                            </a>
                        </div>
                        
                        {/* Related DB Items */}
                        <div className="space-y-4">
                            <RelatedLinks 
                                title="Harmful Ingredients" 
                                items={currRelatedIngredients} 
                                path="ingredients" 
                                showImages={true}
                            />
                            <RelatedLinks 
                                title={currRelatedBrands.length > 1 ? "Brands" : "Brand"}
                                items={currRelatedBrands} 
                                path="brands" 
                                showImages={true}
                            />
                        </div>
                    </div>

                </div>
            </div>
        </InstancePageLayout>
    );
};

export default FoodInstances;