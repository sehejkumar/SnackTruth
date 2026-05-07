import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getBrandDetail } from '../../services/brand';
import InstancePageLayout from '../../components/InstancePageLayout';
import RelatedLinks from "../../components/RelatedLinks";

// Logger
const logBrandDebug = (brand) => {
    try {
        if (!brand) return;
        const sample = (arr) => Array.isArray(arr) ? arr.slice(0, 3) : arr;
        console.groupCollapsed(`[BrandsInstances] Loaded brand ${brand.id} "${brand.name}"`);
        console.log('raw response:', brand);
        console.log('foods sample:', sample(brand?.foods));
        console.log('ingredients sample:', sample(brand?.ingredients));
        console.groupEnd();
    } catch (e) {
        console.debug('[BrandsInstances] debug logging error:', e);
    }
};

const CompanyStat = ({ label, value, icon }) => (
    <div className="flex items-start gap-3 p-4 bg-gray-50 rounded-xl border border-gray-100">
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-white border border-gray-200 flex items-center justify-center text-gray-500">
            {icon}
        </div>
        <div className="min-w-0 flex-1">
            <p className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-0.5">{label}</p>
            <p className="text-sm font-semibold text-gray-800 leading-snug break-words">
                {value || "N/A"}
            </p>
        </div>
    </div>
);

const BrandInstances = () => {
    const { id } = useParams();
    const [currBrand, setCurrBrand] = useState(null);
    const [currRelatedFoods, setCurrRelatedFoods] = useState([]);
    const [currRelatedIngredients, setCurrRelatedIngredients] = useState([]);

    useEffect(() => {
        const fetchData = async () => {
            const brandData = await getBrandDetail(id);
            if (!brandData) return;
            setCurrBrand(brandData);
            logBrandDebug(brandData);
            setCurrRelatedFoods(Array.isArray(brandData.foods) ? brandData.foods : []);
            setCurrRelatedIngredients(Array.isArray(brandData.ingredients) ? brandData.ingredients : []);
        };
        fetchData();
    }, [id]);

    if (!currBrand) {
        return (
            <InstancePageLayout>
                <div className="flex items-center justify-center min-h-[50vh]">
                    <div className="text-gray-400 animate-pulse font-medium">Loading Brand...</div>
                </div>
            </InstancePageLayout>
        );
    }

    // Prepare Map URL
    const mapLocation = currBrand.headquarters && currBrand.headquarters !== "N/A" 
        ? currBrand.headquarters 
        : "United States";
    
    // Standard Google Maps Embed URL
    const mapSrc = `https://maps.google.com/maps?q=${encodeURIComponent(mapLocation)}&t=&z=13&ie=UTF8&iwloc=&output=embed`;

    // Social Media Icons Helper
    const SocialLink = ({ href, icon, label, colorClass }) => {
        if (!href) return null;
        return (
            <a 
                href={href} 
                target="_blank" 
                rel="noopener noreferrer" 
                className="flex items-center gap-3 p-3 rounded-lg hover:bg-gray-50 transition border border-transparent hover:border-gray-100 group"
            >
                <img src={icon} alt={label} className="w-5 h-5 opacity-80 group-hover:opacity-100 transition" />
                <span className={`text-sm font-medium text-gray-600 group-hover:${colorClass} transition`}>{label}</span>
                <span className="ml-auto text-gray-300 group-hover:text-gray-400">→</span>
            </a>
        );
    };

    return (
        <InstancePageLayout>
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                
                {/* --- Header Section --- */}
                <div className="mb-8 border-b border-gray-200 pb-8">
                    <span className="inline-block px-3 py-1 mb-3 text-xs font-semibold tracking-wide text-indigo-800 uppercase bg-indigo-50 rounded-full border border-indigo-100">
                        Company Profile
                    </span>
                    <h1 className="text-3xl md:text-5xl font-extrabold text-gray-900 leading-tight">
                        {currBrand.name}
                    </h1>
                </div>

                <div className="grid lg:grid-cols-3 gap-8">
                    
                    <div className="lg:col-span-2 space-y-8">
                        
                        {/* Description */}
                        <section>
                            <h2 className="text-xl font-bold text-gray-800 mb-4 flex items-center gap-2">
                                <span>🏢</span> About the Company
                            </h2>
                            <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm">
                                <p className="text-gray-700 leading-relaxed text-sm md:text-base">
                                    {currBrand.description || <span className="text-gray-400 italic">No description available.</span>}
                                </p>
                            </div>
                        </section>

                        {/* Company Stats Grid */}
                        <section>
                            <h2 className="text-xl font-bold text-gray-800 mb-4">Key Information</h2>
                            <div className="grid sm:grid-cols-2 gap-4">
                                <CompanyStat 
                                    label="Founded" 
                                    value={currBrand.founded} 
                                    icon={<span className="text-xs">📅</span>} 
                                />
                                <CompanyStat 
                                    label="Headquarters" 
                                    value={currBrand.headquarters} 
                                    icon={<span className="text-xs">📍</span>} 
                                />
                                <CompanyStat 
                                    label="Parent Company" 
                                    value={currBrand.parentCompany} 
                                    icon={<span className="text-xs">💼</span>} 
                                />
                                <CompanyStat 
                                    label="Key Products" 
                                    value={Array.isArray(currBrand.productsSold) ? currBrand.productsSold.join(", ") : null} 
                                    icon={<span className="text-xs">🛍️</span>} 
                                />
                            </div>
                        </section>

                        {/* Map Section */}
                        <section>
                            <div className="flex items-center gap-2 mb-4">
                                <h2 className="text-xl font-bold text-gray-800">Headquarters Location</h2>
                            </div>
                            <div className="bg-white p-2 rounded-2xl border border-gray-200 shadow-sm overflow-hidden">
                                <div className="aspect-video w-full rounded-xl overflow-hidden bg-gray-100 relative">
                                    <iframe
                                        title={`${currBrand.name} Headquarters Location`}
                                        width="100%" 
                                        height="100%" 
                                        style={{ border: 0, position: 'absolute', top:0, left:0 }}
                                        loading="lazy" 
                                        allowFullScreen
                                        src={mapSrc}
                                    ></iframe>
                                </div>
                            </div>
                        </section>
                    </div>


                    <div className="space-y-6 lg:sticky lg:top-6 h-fit">
                        
                        {/* Logo Card */}
                        <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm flex flex-col items-center">
                            <div className="w-full aspect-video bg-gray-50 rounded-xl flex items-center justify-center p-6 mb-4">
                                <img
                                    src={currBrand.media?.logoPhoto || '/logo.jpg'}
                                    alt={currBrand.name}
                                    className="max-w-full max-h-full object-contain"
                                />
                            </div>
                            
                            {currBrand.media?.map && (
                                <a
                                    href={currBrand.media.map} 
                                    target="_blank" 
                                    rel="noopener noreferrer"
                                    className="w-full text-center py-2.5 px-4 bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold rounded-lg transition shadow-sm"
                                >
                                    Visit Website
                                </a>
                            )}
                        </div>

                        {/* Social Media Links */}
                        {currBrand.socialLinks && Object.values(currBrand.socialLinks).some(Boolean) && (
                            <div className="bg-white p-5 rounded-2xl border border-gray-200 shadow-sm">
                                <h3 className="text-xs font-bold text-gray-500 mb-3 uppercase tracking-wider text-center">Connect</h3>
                                <div className="flex flex-col space-y-1">
                                    <SocialLink href={currBrand.socialLinks.twitter} icon="/icons/twitter.png" label="Twitter" colorClass="text-blue-400" />
                                    <SocialLink href={currBrand.socialLinks.instagram} icon="/icons/instagram.png" label="Instagram" colorClass="text-pink-600" />
                                    <SocialLink href={currBrand.socialLinks.facebook} icon="/icons/facebook.png" label="Facebook" colorClass="text-blue-700" />
                                    <SocialLink href={currBrand.socialLinks.tiktok} icon="/icons/tiktok.png" label="TikTok" colorClass="text-black" />
                                    <SocialLink href={currBrand.socialLinks.youtube} icon="/icons/youtube.png" label="YouTube" colorClass="text-red-600" />
                                </div>
                            </div>
                        )}

                        {/* Related DB Items */}
                        <div className="space-y-4">
                            <RelatedLinks
                                title="Products"
                                items={currRelatedFoods}
                                path="foods"
                                showImages={true}
                            />
                            <RelatedLinks
                                title="Harmful Ingredients"
                                items={currRelatedIngredients}
                                path="ingredients"
                                showImages={true}
                            />
                        </div>
                    </div>

                </div>
            </div>
        </InstancePageLayout>
    );
}

export default BrandInstances;