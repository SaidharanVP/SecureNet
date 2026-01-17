import PropTypes from 'prop-types';

const Layout = ({ children }) => {
  return (
    <div className="app-container">
      {children}
    </div>
  );
};

Layout.propTypes = {
  children: PropTypes.node.isRequired,
};

export default Layout;
