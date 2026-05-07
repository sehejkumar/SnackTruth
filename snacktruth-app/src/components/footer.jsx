//This component will serve as the footer which will simply have the name, a small slogan, and copyright/intellectual property info

import React from "react";

const Footer=()=>(
    <footer className="bg-gray-800 text-white mt-16">
        <div className="container mx-auto px-6 py-8 text-center">
            <p className="text-lg font-semibold">SnackTruth</p>
            <p className="text-gray-400 mt-2">Empowering consumers with transparent food information</p>
            <p className="text-gray-500 mt-4 text-sm">&copy; {new Date().getFullYear()} CS373 Fall 2025 Group 10. All Rights Reserved.</p>
        </div>
    </footer>
)

export default Footer;