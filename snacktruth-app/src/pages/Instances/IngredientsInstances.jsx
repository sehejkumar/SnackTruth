import React, { useEffect, useState } from "react";
import { getIngredientDetail } from '../../services/ingredient';
import InstancePageLayout from '../../components/InstancePageLayout';
import { useParams } from "react-router-dom";
import RelatedLinks from "../../components/RelatedLinks";

// Logger
const logIngredientDebug = (ing) => {
    try {
        if (!ing) return;
        const sample = (arr) => Array.isArray(arr) ? arr.slice(0, 3) : arr;
        console.groupCollapsed(`[IngredientsInstances] Loaded ingredient ${ing.id} "${ing.name}"`);
        console.log('raw response:', ing);
        console.log('foods sample:', sample(ing?.foods));
        console.log('brands sample:', sample(ing?.brands));
        console.groupEnd();
    } catch (e) {
        console.debug('[IngredientsInstances] debug logging error:', e);
    }
};

const IngredientsInstances = () => {
    const { id } = useParams();    
    const [currIngredient, setCurrIngredient] = useState(null);
    const [currRelatedFoods, setCurrRelatedFoods] = useState([]);
    const [currRelatedBrands, setCurrRelatedBrands] = useState([]);

    useEffect(() => {
        const fetchIngredientData = async () => {
            const currIng = await getIngredientDetail(id);
            if (!currIng) return;
            setCurrIngredient(currIng);
            logIngredientDebug(currIng);
            
            setCurrRelatedFoods(Array.isArray(currIng.foods) ? currIng.foods : []);
            setCurrRelatedBrands(Array.isArray(currIng.brands) ? currIng.brands : []);
        };
        fetchIngredientData();
    }, [id]);

    if (!currIngredient) {
        return (
            <InstancePageLayout>
                <div className="flex items-center justify-center min-h-[50vh]">
                    <div className="text-gray-400 animate-pulse font-medium">Loading Ingredient...</div>
                </div>
            </InstancePageLayout>
        );
    }

    // --- Helpers ---
    const getWikiUrl = (name) => {
        const cleanName = name.split('(')[0].trim();
        return `https://en.wikipedia.org/wiki/${encodeURIComponent(cleanName.replace(/ /g, '_'))}`;
    };

    const youtubeVideoId = currIngredient.youtube_video_id || currIngredient.youtubeVideoId;
    const youtubeEmbedUrl = youtubeVideoId ? `https://www.youtube.com/embed/${youtubeVideoId}` : null;

    // Data Accessors
    const whyHarmful = currIngredient.whyHarmful || currIngredient.why_harmful || 'N/A';
    const useCase = currIngredient.useCase || currIngredient.use_case || 'N/A';
    const overconsumption = currIngredient.overconsumption || 'N/A';
    const whereProduced = currIngredient.whereProduced || currIngredient.where_produced || 'N/A';
    const alternatives = currIngredient.alternatives || [];

    // Helper for Section Cards
    const SectionCard = ({ title, icon, children, className = "" }) => (
        <section className={className}>
            <h2 className="text-lg font-bold text-gray-800 mb-3 flex items-center gap-2">
                <span className="text-xl">{icon}</span> {title}
            </h2>
            <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm">
                {children}
            </div>
        </section>
    );

    return (
        <InstancePageLayout>
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                
                {/* --- Header Section --- */}
                <div className="mb-8 border-b border-gray-200 pb-8">
                    <span className="inline-block px-3 py-1 mb-3 text-xs font-semibold tracking-wide text-purple-800 uppercase bg-purple-50 rounded-full border border-purple-100">
                        Ingredient Profile
                    </span>
                    <h1 className="text-3xl md:text-5xl font-extrabold text-gray-900 leading-tight">
                        {currIngredient.name}
                    </h1>

                    {/* Warning Banner */}
                    <div className="mt-6 p-4 bg-red-50 border border-red-100 rounded-xl justify-center flex items-start gap-4">
                        <div className="pt-1">
                            <h3 className="text-sm font-bold text-red-900 uppercase tracking-wide">Potentially Harmful</h3>
                            <p className="text-sm text-red-800 mt-1 leading-relaxed">
                                This ingredient has been flagged for potential health risks. Please review the details below.
                            </p>
                        </div>
                    </div>
                </div>

                <div className="grid lg:grid-cols-3 gap-8">
                    
                    <div className="lg:col-span-2 space-y-8">
                        
                        <SectionCard title="Why It's Harmful" icon="⚠️">
                            <p className="text-gray-700 leading-relaxed">{whyHarmful}</p>
                        </SectionCard>

                        <SectionCard title="Common Functions" icon="🛠️">
                            <p className="text-gray-700 leading-relaxed">
                                <span className="font-semibold text-gray-900">Used as:</span> {useCase}
                            </p>
                        </SectionCard>

                        <SectionCard title="Effects of Overconsumption" icon="📉">
                            <p className="text-gray-700 leading-relaxed">{overconsumption}</p>
                        </SectionCard>

                        <SectionCard title="Production Source" icon="🏭">
                            <p className="text-gray-700 leading-relaxed">{whereProduced}</p>
                        </SectionCard>

                        {Array.isArray(alternatives) && alternatives.length > 0 && (
                            <SectionCard title="Safer Alternatives" icon="✅">
                                <ul className="space-y-2">
                                    {alternatives.map((alt, index) => (
                                        <li key={index} className="flex items-center text-gray-700">
                                            <span className="w-5 h-5 flex items-center justify-center bg-green-100 text-green-600 rounded-full text-xs mr-3">✓</span>
                                            {alt}
                                        </li>
                                    ))}
                                </ul>
                            </SectionCard>
                        )}

                        <div className="grid md:grid-cols-2 gap-6 pt-4 border-t border-gray-100">
                            <div>
                                <RelatedLinks 
                                    title="Foods Containing This" 
                                    items={currRelatedFoods} 
                                    path="foods" 
                                    showImages={true}
                                />
                            </div>
                            <div>
                                <RelatedLinks 
                                    title="Brands Using This" 
                                    items={currRelatedBrands} 
                                    path="brands" 
                                    showImages={true}
                                />
                            </div>
                        </div>
                    </div>

                    <div className="space-y-6 lg:sticky lg:top-6 h-fit">
                        
                        {/* Image Card */}
                        {currIngredient.media?.image && (
                            <div className="bg-white p-4 rounded-2xl border border-gray-200 shadow-sm">
                                <div className="aspect-square w-full bg-gray-50 rounded-xl overflow-hidden flex items-center justify-center p-4">
                                    <img 
                                        src={currIngredient.media.image} 
                                        alt={currIngredient.name} 
                                        className="max-w-full max-h-full object-contain"
                                    />
                                </div>
                            </div>
                        )}

                        {/* Quick Facts */}
                        <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm">
                            <h3 className="text-xs font-bold text-gray-500 mb-4 uppercase tracking-wider">Quick Facts</h3>
                            <div className="space-y-4">
                                <div className="flex justify-between items-center pb-3 border-b border-gray-50 last:border-0 last:pb-0">
                                    <span className="text-sm text-gray-600">Found In</span>
                                    <span className="text-sm font-bold text-gray-900 bg-gray-100 px-2 py-1 rounded">{currRelatedFoods.length} Foods</span>
                                </div>
                                <div className="flex justify-between items-center pb-3 border-b border-gray-50 last:border-0 last:pb-0">
                                    <span className="text-sm text-gray-600">Used By</span>
                                    <span className="text-sm font-bold text-gray-900 bg-gray-100 px-2 py-1 rounded">{currRelatedBrands.length} Brands</span>
                                </div>
                            </div>
                        </div>

                        {/* Video */}
                        <div className="bg-white p-4 rounded-2xl border border-gray-200 shadow-sm">
                            <h3 className="text-xs font-bold text-gray-500 mb-3 uppercase tracking-wider text-center">Related Video</h3>
                            {youtubeEmbedUrl ? (
                                <div className="aspect-video w-full rounded-lg overflow-hidden bg-black shadow-inner">
                                    <iframe
                                        className="w-full h-full"
                                        src={youtubeEmbedUrl}
                                        title="YouTube video"
                                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                                        allowFullScreen
                                    ></iframe>
                                </div>
                            ) : (
                                <div className="text-center py-6 bg-gray-50 rounded-lg border border-dashed border-gray-200">
                                    <a 
                                        href={`https://www.youtube.com/results?search_query=what+is+${encodeURIComponent(currIngredient.name)}`}
                                        target="_blank" 
                                        rel="noopener noreferrer" 
                                        className="text-red-600 text-xs font-bold hover:underline flex items-center justify-center gap-1"
                                    >
                                        <span>Search on YouTube</span>
                                        <span>&rarr;</span>
                                    </a>
                                </div>
                            )}
                        </div>

                        {/* Reference */}
                        <div className="bg-white p-5 rounded-2xl border border-gray-200 shadow-sm">
                             <h3 className="text-xs font-bold text-gray-500 mb-3 uppercase tracking-wider text-center">Reference</h3>
                             <a 
                                href={getWikiUrl(currIngredient.name)}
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
                    </div>

                </div>
            </div>
        </InstancePageLayout>
    );
}

export default IngredientsInstances;