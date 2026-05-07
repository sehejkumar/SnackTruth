//This component wills tore various icons seen on the project like a link icon or the search icon
import React from "react";
import {Link, ChevronDown, Search} from 'lucide-react'

//create deperate exports for each icon since we will use each icon in different places
export const LinkIcon = ()=>(
    <Link className="h-4 w-4 ml-1"></Link>
)

export const ChevronDownIcon = ()=>(
    <ChevronDown className="h-5 w-5"></ChevronDown>
)

export const SearchIcon = ()=>(
    <Search className="h-5 w-5 text-gray-400"></Search>
)