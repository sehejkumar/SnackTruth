import Homepage from './pages/Homepage.jsx'
import Navbar from './components/navbar.jsx'
import Footer from './components/footer.jsx'
import About from './pages/About.jsx'
import FoodsPage from './pages/Models/FoodsPage.jsx'
import BrandsPage from './pages/Models/BrandsPage.jsx'
import IngredientsPage from './pages/Models/IngredientsPage.jsx'
import FoodInstances from './pages/Instances/FoodInstances.jsx'
import BrandsInstances from './pages/Instances/BrandsInstances.jsx'
import IngredientsInstances from './pages/Instances/IngredientsInstances.jsx'
import Search from './pages/Search.jsx'
import Visualizations from './pages/Visualizations.jsx'
import ProviderVisualizations from './pages/ProviderVisualizations';
import {BrowserRouter as Router, Routes, Route} from 'react-router-dom'
import HomePage from './pages/Homepage.jsx'

function App() {
  return(
    <Router>
      <div className='bg-gray-50 min-h-screen font-sans'>
        <Navbar/>
        <main>
          <Routes>
            <Route path="/" element={<Homepage/>}/>
            <Route path="/about" element={<About/>}/>
            <Route path="/foods" element={<FoodsPage/>}/>
            <Route path="/foods/:id" element={<FoodInstances/>}/>
            <Route path="/brands" element={<BrandsPage/>}/>
            <Route path="/brands/:id" element={<BrandsInstances/>}/>
            <Route path="/ingredients" element={<IngredientsPage/>}/>
            <Route path="/ingredients/:id" element={<IngredientsInstances/>}/>
            <Route path="/search" element={<Search/>}/>
            <Route path="/visualizations" element={<Visualizations />} />
            <Route path="/provider-visualizations" element={<ProviderVisualizations />} />
            <Route path='*' element={<HomePage/>}/>
          </Routes>
          
        </main>
        <Footer/>
      </div>
    </Router>
  )
}

export default App
