/*
This page is the home page that the user will first see when searching up
snacktruth.me. It will contain various slides 
*/
import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import HomepageSlide1 from "../assets/images/HomePageSlide1.jpg";
import HomepageSlide2 from "../assets/images/HomePageSlide2.jpg";
import HomepageSlide3 from "../assets/images/HomePageSlide3.jpg";

const LeftArrowIcon = () => (
    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="w-6 h-6">
        <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 19.5 8.25 12l7.5-7.5" />
    </svg>
);

const RightArrowIcon = () => (
    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="w-6 h-6">
        <path strokeLinecap="round" strokeLinejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5" />
    </svg>
);


const HomePage = () => {
    const navigate = useNavigate(); // React Router hook for navigation

    const slides = [
        {
            image: HomepageSlide1,
            title: "Explore Food Products",
            subtitle: "Search thousands of products to see detailed nutritional info, food scores (like NOVA and Nutri-Score), and full ingredient lists.",
            buttons: [
                { text: "Explore Foods", link: "/foods", primary: true },
            ]
        },
        {
            image: HomepageSlide2,
            title: "Investigate Ingredients",
            subtitle: "Learn about potentially harmful additives, preservatives, and dyes. See why they're used, their potential risks, and which foods contain them.",
            buttons: [
                { text: "See Harmful Ingredients", link: "/ingredients", primary: true },
            ]
        },
        {
            image: HomepageSlide3,
            title: "Discover Brands",
            subtitle: "See which brands use harmful ingredients in their products, discover their parent companies, and explore their full product lines.",
            buttons: [
                { text: "Search Brands", link: "/brands", primary: true },
            ]
        },
    ];

    //state variables for the current slide the user sees
    const [currSlide, setCurrSlide] = useState(0);

    const prevSlide = () => {
        setCurrSlide((curr) => (curr === 0 ? slides.length - 1 : curr - 1));
    };

    const nextSlide = () => {
        setCurrSlide((curr) => (curr === slides.length - 1 ? 0 : curr + 1));
    };


    return (
        <div className="relative h-[calc(100vh-68px)] w-full overflow-hidden">
            {slides.map((currslide, index) => (
                <div
                    key={index}
                    className={`absolute inset-0 transition-opacity duration-1000 ${
                        index === currSlide ? "opacity-100" : "opacity-0"
                    }`}
                >
                    <img
                        src={currslide.image}
                        alt="Healthy Food Bowl"
                        className="w-full h-full object-cover"
                    />
                    <div className="absolute inset-0 bg-black/50"></div>
                </div>
            ))}

            <div className="relative z-10 flex flex-col items-center justify-center h-full text-white text-center px-4">
                <h1 className="text-5xl md:text-7xl font-extrabold mb-6 leading-tight tracking-tight drop-shadow-lg">
                    {slides[currSlide].title}
                </h1>
                <p className="text-lg md:text-2xl max-w-2xl mb-10 drop-shadow-md font-light text-gray-100">{slides[currSlide].subtitle}</p>
                
                <div className="flex space-x-4">
                    {slides[currSlide].buttons.map((button, btnIndex) => (
                        <button
                            key={btnIndex}
                            onClick={() => navigate(button.link)}
                            className={
                                button.primary 
                                ? "bg-green-600 hover:bg-green-700 text-white font-bold py-3 px-8 rounded-lg transition-transform transform hover:scale-105"
                                : "bg-white/20 backdrop-blur-sm hover:bg-white/30 text-white font-bold py-3 px-8 rounded-lg transition-transform transform hover:scale-105"
                            }
                        >
                            {button.text}
                        </button>
                    ))}
                     <button
                        onClick={() => navigate("/about")}
                        className="bg-transparent border-2 border-white text-white hover:bg-white hover:text-green-800 font-bold py-3 px-8 rounded-full shadow-xl transition-all duration-300 transform hover:scale-105"
                    >
                        Learn More!
                    </button>
                </div>
            </div>

            <button
                onClick={prevSlide}
                className="absolute z-20 left-5 top-1/2 -translate-y-1/2 bg-white/30 p-2 rounded-full text-white hover:bg-white/50 transition"
                aria-label="Previous slide"
            >
                <LeftArrowIcon />
            </button>

            <button
                onClick={nextSlide}
                className="absolute z-20 right-5 top-1/2 -translate-y-1/2 bg-white/30 p-2 rounded-full text-white hover:bg-white/50 transition"
                aria-label="Next slide"
            >
                <RightArrowIcon />
            </button>

            {/* Bottom pagination dots */}
            <div className="absolute bottom-5 left-1/2 -translate-x-1/2 flex space-x-2 z-10">
                {slides.map((_, index) => (
                    <button
                        key={index}
                        onClick={() => setCurrSlide(index)}
                        className={`w-3 h-3 rounded-full ${currSlide === index ? "bg-white" : "bg-white/50"}`}
                        aria-label={`Go to slide ${index + 1}`}
                    ></button>
                ))}
            </div>
        </div>
    );
};

export default HomePage;