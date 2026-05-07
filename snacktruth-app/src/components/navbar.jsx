import React, { useState } from "react"; 
import { Link } from "react-router-dom";

const Navbar = () => {
    const [isOpen, setIsOpen] = useState(false); 

    const navbarItems = [
        { name: 'Home', path: '/' },
        { name: 'About', path: '/about' },
        { name: 'Foods', path: '/foods' },
        { name: 'Brands', path: '/brands' },
        { name: 'Ingredients', path: '/ingredients' },
    
        { name: 'Visualizations', path: '/visualizations' },
        { name: 'Provider Visualizations', path: '/provider-visualizations' },
        { name: 'Search', path: '/search'},
    ];

    return (
        <header className="bg-white/80 backdrop-blur-md shadow-sm sticky top-0 z-50">
            <nav className="container mx-auto px-6 py-3 flex justify-between items-center">
                {/* Logo / brand */}
                <Link 
                    to="/" 
                    className="text-2xl font-bold text-green-600"
                    onClick={() => setIsOpen(false)} // close menu on logo click
                >
                    SnackTruth
                </Link>
                
                {/* Desktop Navbar tabs */}
                <ul className="hidden md:flex items-center space-x-6">
                    {navbarItems.map(item => (
                        <li key={item.name}>
                            <Link 
                                to={item.path} 
                                className="text-gray-600 hover:text-green-600 transition-colors duration-200"
                            >
                                {item.name}
                                <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-green-600 transition-all duration-300 group-hover:w-full"></span>
                            </Link>
                        </li>
                    ))}
                </ul>

                {/* Mobile hamburger button */}
                <button
                    type="button"
                    className="md:hidden inline-flex items-center justify-center p-2 rounded-md text-gray-600 hover:text-green-600 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500"
                    onClick={() => setIsOpen(open => !open)}
                    aria-controls="mobile-nav"
                    aria-expanded={isOpen}
                >
                    <span className="sr-only">Open main menu</span>
                    <svg
                        className="h-6 w-6"
                        xmlns="http://www.w3.org/2000/svg"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                    >
                        {isOpen ? (
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M6 18L18 6M6 6l12 12"
                            />
                        ) : (
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M4 6h16M4 12h16M4 18h16"
                            />
                        )}
                    </svg>
                </button>
            </nav>

            {/* Mobile dropdown menu */}
            {isOpen && (
                <div
                    id="mobile-nav"
                    className="md:hidden bg-white border-t border-gray-200 shadow-sm"
                >
                    <ul className="flex flex-col py-2">
                        {navbarItems.map(item => (
                            <li key={item.name}>
                                <Link
                                    to={item.path}
                                    className="block px-4 py-2 text-gray-700 hover:bg-gray-100 hover:text-green-600"
                                    onClick={() => setIsOpen(false)} // close menu after navigation
                                >
                                    {item.name}
                                </Link>
                            </li>
                        ))}
                    </ul>
                </div>
            )}
        </header>
    )
};

export default Navbar;